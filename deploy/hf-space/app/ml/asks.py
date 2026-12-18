"""Ask-amount optimizer for the donation modal."""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .donor_sim import ASK_CATEGORICAL, ASK_FEATURE_COLUMNS, ASK_NUMERIC, ASK_TIERS

ASK_INTERACTION_COLUMNS = [
    "ask_norm", "ask_x_appeal", "ask_x_returning", "ask_x_lapsed",
    "ask_x_pref", "ask_x_match", "ask_sq",
]

ASK_DEFAULTS: dict[str, Any] = {
    "pet_appeal": 0.5, "sponsor_match": 0, "donor_segment": "new",
    "device": "desktop", "referrer": "campaign", "hour_local": 20,
    "pet_type": "dog", "preference_match": 0, "prior_avg_donation": 0.0,
    "campaign_age_days": 0,
}


def prepare_ask_frame(rows: pd.DataFrame) -> pd.DataFrame:
    df = rows.copy()
    for col, value in ASK_DEFAULTS.items():
        if col not in df.columns:
            df[col] = value
    for col in ASK_CATEGORICAL:
        df[col] = df[col].astype(str)
    for col in ASK_NUMERIC:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0).astype(float)
    ask_norm = df["ask"] / 25.0
    df["ask_norm"] = ask_norm
    df["ask_x_appeal"] = ask_norm * df["pet_appeal"]
    df["ask_x_returning"] = ask_norm * (df["donor_segment"] == "returning").astype(float)
    df["ask_x_lapsed"] = ask_norm * (df["donor_segment"] == "lapsed").astype(float)
    df["ask_x_pref"] = ask_norm * df["preference_match"]
    df["ask_x_match"] = ask_norm * df["sponsor_match"]
    df["ask_sq"] = ask_norm ** 2
    return df


def build_ask_pipeline() -> Pipeline:
    pre = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), ASK_CATEGORICAL),
            ("num", StandardScaler(), ASK_NUMERIC + ASK_INTERACTION_COLUMNS),
        ],
        sparse_threshold=0.0,
    )
    return Pipeline([
        ("pre", pre),
        ("clf", LogisticRegression(alpha=1.0, solver="lbfgs", max_iter=3000)),
    ])


def candidate_frame(context: dict[str, Any], asks: list[int] | None = None) -> pd.DataFrame:
    asks = asks or ASK_TIERS
    base = {**ASK_DEFAULTS, **context}
    rows = []
    for ask in asks:
        row = dict(base)
        row["ask"] = float(ask)
        rows.append(row)
    return prepare_ask_frame(pd.DataFrame(rows))


def candidate_grid(contexts: pd.DataFrame, asks: list[int] | None = None) -> pd.DataFrame:
    """Expand n contexts into n * len(asks) candidate rows (for vectorised scoring)."""
    asks = asks or ASK_TIERS
    frames = []
    for ask in asks:
        part = contexts.copy()
        part["ask"] = float(ask)
        frames.append(part)
    return prepare_ask_frame(pd.concat(frames, ignore_index=True))


def suggest_asks(model: Pipeline, context: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the candidate asks with predicted conversion and expected value."""
    frame = candidate_frame(context)
    probs = model.predict_proba(frame)[:, 1]
    asks = frame["ask"].astype(float).to_numpy()
    out = []
    for ask, prob in zip(asks, probs):
        out.append({
            "ask": float(ask),
            "probability": round(float(prob), 5),
            "expected_value": round(float(prob * ask), 3),
        })
    out.sort(key=lambda r: (-r["expected_value"], -r["probability"], r["ask"]))
    for i, row in enumerate(out):
        row["recommended"] = i == 0
    return out
