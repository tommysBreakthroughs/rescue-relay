"""A transparent synthetic donation environment for Rescue Relay.

Real donor-level transaction logs are scarce and private.  For local development
and for a reproducible offline policy evaluation we use this documented data
generating process (DGP).  The simulator is deliberately simple: one row is one
campaign-page donation decision with a randomly assigned ask.  It is NOT a claim
about real donor behaviour and the notebook labels every result as simulated.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

ASK_TIERS = [5, 10, 25, 50, 100]
DONOR_SEGMENTS = ["new", "returning", "lapsed"]
DEVICES = ["desktop", "mobile", "tablet"]
REFERRERS = ["campaign", "social", "email", "direct"]
PET_TYPES = ["dog", "cat"]

CONTEXT_COLUMNS = [
    "pet_appeal", "sponsor_match", "donor_segment", "device", "referrer",
    "hour_local", "pet_type", "preference_match", "prior_avg_donation",
    "campaign_age_days",
]
ASK_FEATURE_COLUMNS = CONTEXT_COLUMNS + ["ask"]
ASK_CATEGORICAL = ["donor_segment", "device", "referrer", "pet_type"]
ASK_NUMERIC = [
    "pet_appeal", "sponsor_match", "hour_local", "preference_match",
    "prior_avg_donation", "campaign_age_days", "ask",
]


def _sigmoid(x: np.ndarray | float) -> np.ndarray | float:
    return 1.0 / (1.0 + np.exp(-np.asarray(x, dtype=float)))


def sample_contexts(
    n: int,
    rng: np.random.Generator,
    pet_appeals: np.ndarray | list[float] | None = None,
) -> pd.DataFrame:
    """Draw n independent campaign-page contexts."""
    if pet_appeals is not None and len(pet_appeals) > 0:
        appeal_pool = np.asarray(pet_appeals, dtype=float)
        pet_appeal = rng.choice(appeal_pool, size=n, replace=True)
    else:
        pet_appeal = rng.beta(2.0, 2.0, size=n)
    segment = rng.choice(DONOR_SEGMENTS, size=n, p=[0.55, 0.30, 0.15])
    prior = np.where(
        segment == "new", 0.0,
        np.where(segment == "returning", rng.lognormal(np.log(25), 0.7, n), rng.lognormal(np.log(15), 0.7, n)),
    )
    hour = rng.integers(0, 24, n)
    return pd.DataFrame({
        "pet_appeal": np.round(pet_appeal, 4),
        "sponsor_match": rng.binomial(1, 0.35, n),
        "donor_segment": segment,
        "device": rng.choice(DEVICES, size=n, p=[0.55, 0.40, 0.05]),
        "referrer": rng.choice(REFERRERS, size=n, p=[0.50, 0.25, 0.15, 0.10]),
        "hour_local": hour,
        "pet_type": rng.choice(PET_TYPES, size=n, p=[0.55, 0.45]),
        "preference_match": rng.binomial(1, 0.55, n),
        "prior_avg_donation": np.round(prior, 2),
        "campaign_age_days": rng.integers(0, 60, n),
    })


def donation_probability(ctx: pd.DataFrame, ask: float | np.ndarray) -> np.ndarray:
    """The simulator's true probability of a donation at a given ask."""
    ask = np.asarray(ask, dtype=float)
    appeal = ctx["pet_appeal"].to_numpy(dtype=float)
    evening = ((ctx["hour_local"].to_numpy() >= 18) & (ctx["hour_local"].to_numpy() <= 22)).astype(float)
    base = (
        -3.25
        + 1.10 * appeal
        + 0.45 * ctx["sponsor_match"].to_numpy(dtype=float)
        + 0.42 * (ctx["donor_segment"].to_numpy() == "returning").astype(float)
        + 0.18 * (ctx["donor_segment"].to_numpy() == "lapsed").astype(float)
        + 0.28 * ctx["preference_match"].to_numpy(dtype=float)
        + 0.16 * (ctx["referrer"].to_numpy() == "email").astype(float)
        + 0.10 * (ctx["referrer"].to_numpy() == "social").astype(float)
        + 0.06 * evening
        - 0.05 * (ctx["device"].to_numpy() == "mobile").astype(float)
        + 0.16 * np.log1p(ctx["prior_avg_donation"].to_numpy(dtype=float) / 10.0)
        - 0.002 * ctx["campaign_age_days"].to_numpy(dtype=float)
    )
    # Engaged donors are less price-sensitive.  This gives the optimizer a
    # genuine context-dependent reason to recommend different asks: a new,
    # low-appeal visitor tends to see $25 while a returning, engaged supporter
    # with a preference match can support a larger ask.
    price_sensitivity = (
        0.95
        - 0.25 * appeal
        - 0.45 * (ctx["donor_segment"].to_numpy() == "returning").astype(float)
        - 0.15 * (ctx["donor_segment"].to_numpy() == "lapsed").astype(float)
        - 0.20 * ctx["preference_match"].to_numpy(dtype=float)
    )
    return _sigmoid(base - price_sensitivity * (ask / 25.0))


def sample_donor_logs(
    n: int = 60_000,
    seed: int = 11,
    pet_appeals: np.ndarray | list[float] | None = None,
) -> pd.DataFrame:
    """Return a randomised-ask log with observed donation outcomes."""
    rng = np.random.default_rng(seed)
    ctx = sample_contexts(n, rng, pet_appeals)
    ask = rng.choice(ASK_TIERS, size=n, p=[0.2] * len(ASK_TIERS))
    p = donation_probability(ctx, ask)
    donated = (rng.random(n) < p).astype(int)
    out = ctx.copy()
    out["logged_ask"] = ask
    out["donated"] = donated
    out["amount"] = out["logged_ask"] * out["donated"]
    out["propensity"] = 0.2
    return out


def true_policy_value(contexts: pd.DataFrame, ask_by_row: np.ndarray) -> float:
    """Expected donation revenue per session under known DGP probabilities."""
    p = donation_probability(contexts, ask_by_row)
    return float(np.mean(p * np.asarray(ask_by_row, dtype=float)))
