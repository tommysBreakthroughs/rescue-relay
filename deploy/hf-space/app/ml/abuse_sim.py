"""Synthetic community-action events for developing the abuse filter.

Only features that a production endpoint would collect (or that the browser can
observe for a first-pass screen) are included.  The labels are synthetic and are
used to test that the classifier architecture learns the intended pattern.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

ACTION_FEATURES = [
    "dwell_ms", "actions_last_24h", "seconds_since_last_action",
    "copy_succeeded", "new_visitor", "is_webdriver",
]


def sample_action_events(n: int = 12_000, seed: int = 23) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n_bot = int(round(0.22 * n))
    n_legit = n - n_bot
    n_obvious = int(round(0.35 * n_bot))
    n_stealth = int(round(0.45 * n_bot))
    n_mimic = n_bot - n_obvious - n_stealth

    def human_frame(size: int) -> pd.DataFrame:
        return pd.DataFrame({
            "dwell_ms": rng.lognormal(np.log(8000), 0.80, size).round(1),
            "actions_last_24h": (rng.poisson(1.2, size) + (rng.random(size) < 0.05) * rng.integers(3, 8, size)).astype(float),
            "seconds_since_last_action": rng.lognormal(np.log(300), 1.0, size).round(2),
            "copy_succeeded": rng.binomial(1, 0.70, size).astype(float),
            "new_visitor": rng.binomial(1, 0.50, size).astype(float),
            "is_webdriver": np.zeros(size, dtype=float),
        })

    def frame(kind: str, size: int) -> pd.DataFrame:
        if kind == "legit":
            out = human_frame(size)
        elif kind == "obvious_bot":
            out = pd.DataFrame({
                "dwell_ms": rng.lognormal(np.log(700), 0.5, size).round(1),
                "actions_last_24h": rng.integers(15, 80, size).astype(float),
                "seconds_since_last_action": rng.lognormal(np.log(1.5), 0.5, size).round(2),
                "copy_succeeded": rng.binomial(1, 0.85, size).astype(float),
                "new_visitor": rng.binomial(1, 0.80, size).astype(float),
                "is_webdriver": rng.binomial(1, 0.45, size).astype(float),
            })
        elif kind == "stealth":
            out = pd.DataFrame({
                "dwell_ms": rng.lognormal(np.log(2500), 0.5, size).round(1),
                "actions_last_24h": (rng.poisson(8, size) + 2).astype(float),
                "seconds_since_last_action": rng.lognormal(np.log(10), 0.5, size).round(2),
                "copy_succeeded": rng.binomial(1, 0.80, size).astype(float),
                "new_visitor": rng.binomial(1, 0.60, size).astype(float),
                "is_webdriver": np.zeros(size, dtype=float),
            })
        else:  # mimic: looks almost exactly like a human in observable features
            out = human_frame(size)
            out["is_webdriver"] = rng.binomial(1, 0.05, size).astype(float)
        out["is_bot"] = 0 if kind == "legit" else 1
        return out

    out = pd.concat([
        frame("legit", n_legit),
        frame("obvious_bot", n_obvious),
        frame("stealth", n_stealth),
        frame("mimic", n_mimic),
    ], ignore_index=True)
    return out.sample(frac=1.0, random_state=seed).reset_index(drop=True)
