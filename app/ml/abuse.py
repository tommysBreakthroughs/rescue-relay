"""Lightweight abuse filter for sponsor-matched community actions."""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ABUSE_THRESHOLD = 0.80
ABUSE_RAW_COLUMNS = [
    "dwell_ms", "actions_last_24h", "seconds_since_last_action",
    "copy_succeeded", "new_visitor", "is_webdriver",
]
ABUSE_FEATURES = ABUSE_RAW_COLUMNS + ["dwell_per_action", "action_rate"]
ABUSE_DEFAULTS = {
    "dwell_ms": 1000.0, "actions_last_24h": 0.0, "seconds_since_last_action": 3600.0,
    "copy_succeeded": 0.0, "new_visitor": 1.0, "is_webdriver": 0.0,
}


def _prepare(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col, value in ABUSE_DEFAULTS.items():
        if col not in out.columns:
            out[col] = value
    for col in ["dwell_ms", "actions_last_24h", "seconds_since_last_action",
                "copy_succeeded", "new_visitor", "is_webdriver"]:
        out[col] = pd.to_numeric(out[col], errors="coerce").fillna(ABUSE_DEFAULTS[col]).astype(float)
    dwell = np.maximum(out["dwell_ms"], 1.0)
    actions = np.maximum(out["actions_last_24h"], 0.0)
    out["dwell_per_action"] = dwell / (actions + 1.0)
    out["action_rate"] = actions / (1.0 + np.maximum(out["seconds_since_last_action"], 0.0) / 3600.0)
    # Log transforms keep heavy-tailed timing features well behaved.
    for col in ["dwell_ms", "dwell_per_action", "action_rate", "actions_last_24h", "seconds_since_last_action"]:
        out[col] = np.log1p(np.maximum(out[col].to_numpy(dtype=float), 0.0))
    return out[ABUSE_FEATURES]


def build_abuse_pipeline() -> Pipeline:
    return Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
        ("clf", LogisticRegression(alpha=1.0, solver="lbfgs", max_iter=2000)),
    ])


def predict_abuse_score(model: Pipeline, event: dict[str, Any]) -> float:
    frame = _prepare(pd.DataFrame([{**ABUSE_DEFAULTS, **event}]))
    return float(model.predict_proba(frame)[0, 1])
