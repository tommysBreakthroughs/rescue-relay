#!/usr/bin/env python
"""Train the ask optimizer and the abuse filter on documented synthetic data.

All metrics produced here are simulation metrics.  They establish that the
pipeline can learn, calibrate and serve the intended decision rules; they are
not evidence about real donor behaviour.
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
from sklearn.metrics import (
    brier_score_loss, precision_score, recall_score, roc_auc_score, roc_curve,
    f1_score,
)
from sklearn.model_selection import train_test_split

from app.ml.abuse import ABUSE_RAW_COLUMNS, ABUSE_THRESHOLD, build_abuse_pipeline, _prepare as prepare_abuse
from app.ml.abuse_sim import sample_action_events
from app.ml.asks import ASK_TIERS, build_ask_pipeline, candidate_grid, prepare_ask_frame
from app.ml.donor_sim import (
    ASK_FEATURE_COLUMNS, CONTEXT_COLUMNS, donation_probability, sample_contexts,
    sample_donor_logs,
)


def fit_and_evaluate_ask(out_dir: Path, figs: Path) -> dict:
    logs = sample_donor_logs(60_000, seed=11)
    X = logs[CONTEXT_COLUMNS].copy()
    X["ask"] = logs["logged_ask"].astype(float)
    y = logs["donated"].to_numpy()
    X_train, X_test, y_train, y_test = train_test_split(
        prepare_ask_frame(X), y, test_size=0.2, random_state=7, stratify=y
    )
    pipe = build_ask_pipeline()
    pipe.fit(X_train, y_train)
    proba = pipe.predict_proba(X_test)[:, 1]
    metrics = {
        "training_rows": int(len(X_train)),
        "holdout_rows": int(len(X_test)),
        "donation_rate_in_logs": round(float(y.mean()), 4),
        "holdout_roc_auc": round(float(roc_auc_score(y_test, proba)), 4),
        "holdout_brier": round(float(brier_score_loss(y_test, proba)), 4),
        "model": "one-hot context + standardised ask-interaction logistic regression",
        "validation": "randomised-ask log; stratified 80/20 holdout; iid synthetic sessions",
    }

    # Offline policy evaluation against the known simulator.
    eval_ctx = sample_contexts(10_000, np.random.default_rng(999))
    true_matrix = np.column_stack([donation_probability(eval_ctx, ask) * ask for ask in ASK_TIERS])
    oracle_value = float(true_matrix.max(axis=1).mean())
    fixed = {str(ask): round(float(true_matrix[:, j].mean()), 4) for j, ask in enumerate(ASK_TIERS)}
    random_value = float(true_matrix.mean())
    grid = candidate_grid(eval_ctx)
    probs = pipe.predict_proba(grid)[:, 1].reshape(len(ASK_TIERS), len(eval_ctx)).T
    pred_ev = probs * np.asarray(ASK_TIERS, dtype=float)[None, :]
    chosen_idx = pred_ev.argmax(axis=1)
    learned_value = float(true_matrix[np.arange(len(eval_ctx)), chosen_idx].mean())
    learned_donation_rate = float(np.column_stack([
        donation_probability(eval_ctx, ask) for ask in ASK_TIERS
    ])[np.arange(len(eval_ctx)), chosen_idx].mean())
    best_fixed = max(fixed.values())
    metrics.update({
        "policy_eval_sessions": int(len(eval_ctx)),
        "policy_eval_note": "Expected revenue per session under the simulator's true probabilities; synthetic, iid, not causal.",
        "fixed_ask_revenue_per_session": fixed,
        "random_ask_revenue_per_session": round(random_value, 4),
        "oracle_revenue_per_session": round(oracle_value, 4),
        "learned_policy_revenue_per_session": round(learned_value, 4),
        "learned_policy_donation_rate": round(learned_donation_rate, 4),
        "uplift_vs_fixed_25_pct": round(100.0 * (learned_value / fixed["25"] - 1.0), 2),
        "uplift_vs_best_fixed_pct": round(100.0 * (learned_value / best_fixed - 1.0), 2),
        "oracle_gap_closed_pct": round(100.0 * (learned_value - best_fixed) / max(oracle_value - best_fixed, 1e-12), 2),
        "chosen_ask_counts": {str(ask): int((chosen_idx == j).sum()) for j, ask in enumerate(ASK_TIERS)},
    })

    fig, ax = plt.subplots(figsize=(6.0, 4.0))
    names = ["random", "fixed $25", "best fixed", "learned", "oracle"]
    values = [random_value, fixed["25"], best_fixed, learned_value, oracle_value]
    ax.bar(names, values, color=["#c9d6df", "#9ec5d8", "#7fb3cc", "#2f7f9f", "#13556e"])
    ax.set_ylabel("Expected donation revenue per session (USD)")
    ax.set_title("Simulated offline policy evaluation")
    for i, value in enumerate(values):
        ax.text(i, value + 0.05, f"{value:.2f}", ha="center", fontsize=9)
    fig.tight_layout(); fig.savefig(figs / "ask_policy.png", dpi=160); plt.close(fig)

    joblib.dump(pipe, out_dir / "ask_optimizer.joblib")
    return metrics


def fit_and_evaluate_abuse(out_dir: Path, figs: Path) -> dict:
    events = sample_action_events(12_000, seed=23)
    y = events["is_bot"].to_numpy()
    X = prepare_abuse(events[ABUSE_RAW_COLUMNS])
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=13, stratify=y)
    pipe = build_abuse_pipeline()
    pipe.fit(X_train, y_train)
    proba = pipe.predict_proba(X_test)[:, 1]
    pred = (proba >= ABUSE_THRESHOLD).astype(int)
    # Threshold that reaches >=0.95 precision on holdout, for the model card.
    candidates = []
    for threshold in np.linspace(0.05, 0.99, 95):
        p = (proba >= threshold).astype(int)
        if p.sum() == 0:
            continue
        precision = precision_score(y_test, p, zero_division=0)
        if precision >= 0.95:
            candidates.append((float(threshold), float(precision), float(recall_score(y_test, p))))
    precision_threshold = max((c[0] for c in candidates), default=ABUSE_THRESHOLD)
    metrics = {
        "training_rows": int(len(X_train)),
        "holdout_rows": int(len(X_test)),
        "bot_share": round(float(y.mean()), 4),
        "holdout_roc_auc": round(float(roc_auc_score(y_test, proba)), 4),
        "threshold": ABUSE_THRESHOLD,
        "precision_at_threshold": round(float(precision_score(y_test, pred, zero_division=0)), 4),
        "recall_at_threshold": round(float(recall_score(y_test, pred, zero_division=0)), 4),
        "f1_at_threshold": round(float(f1_score(y_test, pred, zero_division=0)), 4),
        "threshold_for_95_pct_precision": round(precision_threshold, 3),
        "model": "logistic regression on timing + action features",
        "validation": "iid synthetic event holdout; not tested against adversarial bots",
        "caveat": "Client-supplied timing features are only a first pass. Production must use server-side rate limits, accounts, payment-risk signals and sponsor caps.",
    }
    fpr, tpr, _ = roc_curve(y_test, proba)
    fig, ax = plt.subplots(figsize=(5.0, 4.2))
    ax.plot(fpr, tpr)
    ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate")
    ax.set_title(f"Abuse filter ROC (AUC {metrics['holdout_roc_auc']:.3f})")
    fig.tight_layout(); fig.savefig(figs / "abuse_roc.png", dpi=160); plt.close(fig)
    joblib.dump(pipe, out_dir / "abuse_filter.joblib")
    return metrics


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=str(ROOT / "models"))
    ap.add_argument("--figures", default=str(ROOT / "docs/metrics"))
    args = ap.parse_args()
    out_dir = Path(args.out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    figs = Path(args.figures); figs.mkdir(parents=True, exist_ok=True)
    ask = fit_and_evaluate_ask(out_dir, figs)
    abuse = fit_and_evaluate_abuse(out_dir, figs)
    ask.update({
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "scikit_learn": sklearn.__version__,
        "caveat": "Synthetic donor logs; see the notebook for the DGP and all limitations.",
    })
    abuse.update({
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "scikit_learn": sklearn.__version__,
    })
    (out_dir / "ask_metrics.json").write_text(json.dumps(ask, indent=2))
    (out_dir / "abuse_metrics.json").write_text(json.dumps(abuse, indent=2))
    print("ASK", json.dumps(ask, indent=2))
    print("ABUSE", json.dumps(abuse, indent=2))
    print("saved models to", out_dir)


if __name__ == "__main__":
    main()
