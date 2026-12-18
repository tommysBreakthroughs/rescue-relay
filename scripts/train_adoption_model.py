#!/usr/bin/env python
"""Train, validate and save the adoption-appeal model.

Data: public PetFinder.my Adoption Prediction training set.  The Zenodo mirror
used by the project README is a copy of that historical Kaggle data.  Images
are not used, which keeps the model small and CPU-only.
"""
from __future__ import annotations

import argparse
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    accuracy_score, average_precision_score, balanced_accuracy_score,
    brier_score_loss, confusion_matrix, precision_score, recall_score,
    roc_auc_score, roc_curve,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from app.ml.adoption import (
    TARGET_DEFINITION, build_adoption_pipeline, prepare_adoption_frame,
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data/raw/train/train.csv"))
    ap.add_argument("--out-model", default=str(ROOT / "models/adoption_appeal.joblib"))
    ap.add_argument("--out-metrics", default=str(ROOT / "models/adoption_metrics.json"))
    ap.add_argument("--out-figures", default=str(ROOT / "docs/metrics"))
    args = ap.parse_args()

    raw = pd.read_csv(args.data)
    y = (raw["AdoptionSpeed"] <= 2).astype(int).to_numpy()
    X = prepare_adoption_frame(raw)
    pipe = build_adoption_pipeline()

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    proba = cross_val_predict(pipe, X, y, cv=cv, method="predict_proba", n_jobs=5)[:, 1]
    pred = (proba >= 0.5).astype(int)
    metrics = {
        "target": TARGET_DEFINITION,
        "rows": int(len(raw)),
        "positive_rate": round(float(y.mean()), 4),
        "validation": "5-fold stratified cross-validation",
        "roc_auc": round(float(roc_auc_score(y, proba)), 4),
        "average_precision": round(float(average_precision_score(y, proba)), 4),
        "brier": round(float(brier_score_loss(y, proba)), 4),
        "accuracy_at_0.5": round(float(accuracy_score(y, pred)), 4),
        "balanced_accuracy_at_0.5": round(float(balanced_accuracy_score(y, pred)), 4),
        "precision_at_0.5": round(float(precision_score(y, pred)), 4),
        "recall_at_0.5": round(float(recall_score(y, pred)), 4),
        "model": "TF-IDF + one-hot + logistic regression (alpha=1.0)",
        "feature_groups": "pet attributes, breed/state, description text, photo/video counts",
        "n_features": int(len(pipe.fit(X, y).named_steps["pre"].get_feature_names_out())),
        "limitations": [
            "Historical 2019-2020 PetFinder.my listings; no images are used.",
            "Adoption speed is not donation behaviour; it is a triage signal only.",
            "New breed labels or listing practices can shift the feature distribution.",
        ],
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "scikit_learn": sklearn.__version__,
    }

    # Figures for the notebook / writeup.
    out_fig = Path(args.out_figures); out_fig.mkdir(parents=True, exist_ok=True)
    fpr, tpr, _ = roc_curve(y, proba)
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    ax.plot(fpr, tpr, label=f"AUC = {metrics['roc_auc']:.3f}")
    ax.plot([0, 1], [0, 1], "--", color="grey", linewidth=1)
    ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate")
    ax.set_title("Adoption appeal: 5-fold ROC")
    ax.legend(loc="lower right"); fig.tight_layout(); fig.savefig(out_fig / "adoption_roc.png", dpi=160); plt.close(fig)

    frac, mean_pred = calibration_curve(y, proba, n_bins=10, strategy="quantile")
    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    ax.plot([0, 1], [0, 1], "--", color="grey", linewidth=1)
    ax.plot(mean_pred, frac, marker="o")
    ax.set_xlabel("Predicted probability"); ax.set_ylabel("Observed frequency")
    ax.set_title("Adoption appeal: calibration"); fig.tight_layout(); fig.savefig(out_fig / "adoption_calibration.png", dpi=160); plt.close(fig)

    cm = confusion_matrix(y, pred)
    fig, ax = plt.subplots(figsize=(4.2, 3.8))
    ax.imshow(cm, cmap="Blues")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center")
    ax.set_xticks([0, 1], ["Pred. slow", "Pred. fast"]); ax.set_yticks([0, 1], ["Slow", "Fast"])
    ax.set_title("Adoption appeal confusion matrix (0.5)")
    fig.tight_layout(); fig.savefig(out_fig / "adoption_confusion.png", dpi=160); plt.close(fig)

    # Refit on all rows and persist.
    pipe.fit(X, y)
    Path(args.out_model).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipe, args.out_model)
    Path(args.out_metrics).write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))
    print("saved", args.out_model)


if __name__ == "__main__":
    main()
