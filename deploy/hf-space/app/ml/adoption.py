"""Adoption-appeal model for Rescue Relay.

The model predicts whether a listed pet is adopted within 30 days, using the
public PetFinder.my Adoption Prediction dataset (14,993 profiles).  It is a
deliberately small, CPU-only linear model so that the product can run without a
paid AI API.  The same feature preparation is used by training and inference.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

TARGET_DEFINITION = "AdoptionSpeed <= 2 (adopted within 30 days)"
CATEGORICAL = [
    "Type", "Breed1", "Breed2", "Gender", "Color1", "Color2", "Color3",
    "MaturitySize", "FurLength", "Vaccinated", "Dewormed", "Sterilized",
    "Health", "State",
]
NUMERIC = ["Age", "Quantity", "Fee", "VideoAmt", "PhotoAmt"]
ENGINEERED = ["desc_len", "desc_words", "desc_excl", "age_log", "fee_pos"]
TEXT = "Description"

RAW_DEFAULTS: dict[str, Any] = {
    "Type": 1, "Breed1": 0, "Breed2": 0, "Gender": 1, "Color1": 1, "Color2": 0,
    "Color3": 0, "MaturitySize": 2, "FurLength": 1, "Vaccinated": 2,
    "Dewormed": 2, "Sterilized": 2, "Health": 1, "Quantity": 1, "Fee": 0,
    "State": 41326, "VideoAmt": 0, "PhotoAmt": 1, "Description": "",
}

# Human-readable labels for the categories used by the model.
CATEGORY_LABELS: dict[str, dict[int, str]] = {
    "Type": {1: "Dog", 2: "Cat"},
    "Gender": {1: "Male", 2: "Female", 3: "Mixed"},
    "MaturitySize": {1: "Small", 2: "Medium", 3: "Large", 4: "Extra large"},
    "FurLength": {1: "Short", 2: "Medium", 3: "Long"},
    "Vaccinated": {1: "Yes", 2: "No", 3: "Not sure"},
    "Dewormed": {1: "Yes", 2: "No", 3: "Not sure"},
    "Sterilized": {1: "Yes", 2: "No", 3: "Not sure"},
    "Health": {1: "Healthy", 2: "Minor injury", 3: "Unhealthy"},
}
NUMERIC_LABELS = {
    "Age": "Age (months)", "Quantity": "Litter size", "Fee": "Adoption fee",
    "VideoAmt": "Videos", "PhotoAmt": "Photos", "desc_len": "Description length",
    "desc_words": "Description word count", "desc_excl": "Exclamation marks",
    "age_log": "Age (log scale)", "fee_pos": "Fee > 0",
}


def prepare_adoption_frame(raw: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with the columns and engineered features the pipeline needs."""
    df = raw.copy()
    for col, value in RAW_DEFAULTS.items():
        if col not in df.columns:
            df[col] = value
    for col in CATEGORICAL:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(RAW_DEFAULTS.get(col, 0)).astype(int)
    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0).astype(float)
    df[TEXT] = df[TEXT].fillna("").astype(str)
    df["desc_len"] = df[TEXT].str.len()
    df["desc_words"] = df[TEXT].str.split().str.len().fillna(0)
    df["desc_excl"] = df[TEXT].str.count("!")
    df["age_log"] = np.log1p(np.maximum(df["Age"], 0))
    df["fee_pos"] = (df["Fee"] > 0).astype(int)
    return df


def build_adoption_pipeline() -> Pipeline:
    """The exact production pipeline (also used in cross-validation)."""
    pre = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=5), CATEGORICAL),
            (
                "num",
                Pipeline([
                    ("impute", SimpleImputer(strategy="median")),
                    ("scale", StandardScaler()),
                ]),
                NUMERIC + ENGINEERED,
            ),
            (
                "txt",
                TfidfVectorizer(
                    max_features=30_000,
                    ngram_range=(1, 2),
                    min_df=3,
                    sublinear_tf=True,
                    stop_words="english",
                ),
                TEXT,
            ),
        ],
        sparse_threshold=1.0,
    )
    return Pipeline([
        ("pre", pre),
        ("clf", LogisticRegression(alpha=1.0, solver="newton-cg", max_iter=2000)),
    ])


def friendly_feature_name(name: str) -> str:
    """Turn a ColumnTransformer feature name into a short human label."""
    if name.startswith("txt__"):
        return f"Description mentions “{name[5:]}”"
    if name.startswith("num__"):
        return NUMERIC_LABELS.get(name[5:], name[5:].replace("_", " "))
    if name.startswith("cat__"):
        rest = name[5:]
        for col in sorted(CATEGORICAL, key=len, reverse=True):
            prefix = col + "_"
            if rest.startswith(prefix):
                value = rest[len(prefix):]
                try:
                    int_value = int(value)
                except ValueError:
                    return rest
                if col in CATEGORY_LABELS:
                    return f"{col}: {CATEGORY_LABELS[col].get(int_value, int_value)}"
                return f"{col} #{int_value}"
        return rest.replace("_", " ")
    return name.replace("_", " ")


def explain_adoption(pipeline: Pipeline, prepared: pd.DataFrame, top_k: int = 4) -> list[dict[str, Any]]:
    """Return the strongest positive and negative linear contributions for one row."""
    pre = pipeline.named_steps["pre"]
    clf = pipeline.named_steps["clf"]
    vector = pre.transform(prepared.iloc[[0]])
    if hasattr(vector, "toarray"):
        values = vector.toarray().ravel()
    else:
        values = np.asarray(vector).ravel()
    names = pre.get_feature_names_out()
    coefs = clf.coef_[0]
    contrib = values * coefs
    order = np.argsort(np.abs(contrib))[::-1]
    out: list[dict[str, Any]] = []
    for idx in order:
        value = float(contrib[idx])
        if abs(value) < 1e-6:
            continue
        out.append({
            "feature": str(names[idx]),
            "label": friendly_feature_name(str(names[idx])),
            "contribution": round(value, 4),
            "direction": "raises" if value > 0 else "lowers",
        })
        if len(out) >= top_k * 2:
            break
    return out


def load_label_file(path: str | Path) -> dict[int, str]:
    """Load a PetFinder label CSV (BreedID/Type/BreedName etc.)."""
    path = Path(path)
    if not path.exists():
        return {}
    df = pd.read_csv(path)
    key = "BreedID" if "BreedID" in df.columns else "StateID" if "StateID" in df.columns else None
    name = "BreedName" if "BreedName" in df.columns else "StateName" if "StateName" in df.columns else None
    if not key or not name:
        return {}
    return {int(row[key]): str(row[name]) for _, row in df.iterrows()}
