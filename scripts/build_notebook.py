#!/usr/bin/env python
"""Build the self-contained Kaggle analysis notebook for Rescue Relay."""
from __future__ import annotations

from pathlib import Path
import textwrap

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebooks" / "rescue_relay_analysis.ipynb"


def cell(src: str) -> str:
    return textwrap.dedent(src).strip("\n")


cells = []

cells.append(("markdown", cell('''
# Rescue Relay: small actions, real shelter funding

**PetFinder.my · AI Fur Good 2027 — public analysis notebook**

Rescue Relay is a working digital fundraising system for shelters and rescuers. A rescuer turns a pet profile into a shareable relay; supporters make a small gift and can unlock a sponsor match by taking a verified action. Three CPU-only models do the real work:

1. **Adoption appeal** ranks pets by the chance they are adopted within 30 days, using the historical PetFinder.my Adoption Prediction corpus.
2. **Ask optimizer** chooses suggested gift amounts from donor context. It is trained and evaluated on a documented synthetic donor log because real donor-level transaction data is private and scarce.
3. **Abuse filter** protects sponsor-matched actions using action timing and volume features, also evaluated on synthetic logs.

The deployed app calls no paid AI API and keeps a transparent SQLite ledger. All payment steps in the demo are simulated. Nothing in this notebook is a forecast of real donor behaviour; results are validation for a prototype and a plan for a pilot.
''')))

cells.append(("code", cell('''
%matplotlib inline
from pathlib import Path
import io
import urllib.request
import zipfile

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display

from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, average_precision_score, balanced_accuracy_score,
    brier_score_loss, confusion_matrix, precision_score, recall_score,
    roc_auc_score, roc_curve,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

print("numpy", np.__version__, "pandas", pd.__version__)


def find_train_csv():
    """Find an attached PetFinder Adoption Prediction train.csv, or use the public mirror."""
    candidates = []
    kaggle = Path("/kaggle/input")
    if kaggle.exists():
        candidates += list(kaggle.rglob("train.csv"))
    for relative in (
        Path("../data/raw/train/train.csv"),
        Path("data/raw/train/train.csv"),
        Path("/tmp/petfinder-train/train.csv"),
    ):
        if relative.exists():
            candidates.append(relative)
    for path in candidates:
        try:
            if "AdoptionSpeed" in pd.read_csv(path, nrows=1).columns:
                return path
        except Exception:
            pass
    target = Path("/tmp/petfinder-train/train.csv")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        url = "https://zenodo.org/records/2654452/files/train.zip"
        print("Downloading public historical mirror from", url)
        with urllib.request.urlopen(url, timeout=180) as response:
            archive = zipfile.ZipFile(io.BytesIO(response.read()))
        member = [n for n in archive.namelist() if n.endswith("train.csv") and not n.startswith("__MACOSX")][0]
        target.write_bytes(archive.read(member))
    return target


DATA_PATH = find_train_csv()
df = pd.read_csv(DATA_PATH)
print("Using", DATA_PATH)
print("Rows, columns:", df.shape)
df.head(3)
''')))

cells.append(("markdown", cell('''
## 1. The historical PetFinder.my data

The target comes from the 2019 PetFinder.my Adoption Prediction competition. AdoptionSpeed is an ordinal label: 0 means adopted on the same day as listing, 1 within a week, 2 within a month, 3 within 90 days, and 4 after 90 days or not adopted. We define the product-safe binary target **adopted within 30 days = AdoptionSpeed <= 2**. This is a triage signal, not a donation model.
''')))

cells.append(("code", cell('''
target = (df["AdoptionSpeed"] <= 2).astype(int)
print("Positive rate (adopted within 30 days):", round(float(target.mean()), 4))
print()
print(df["AdoptionSpeed"].value_counts(normalize=True).sort_index().round(4).to_string())
print()
print("Selected feature ranges:")
print(df[["Age", "Fee", "PhotoAmt", "VideoAmt"]].describe().round(2).to_string())

fig, axes = plt.subplots(1, 3, figsize=(15, 3.8))
df["AdoptionSpeed"].value_counts().sort_index().plot.bar(ax=axes[0], color="#2f7f9f")
axes[0].set_title("AdoptionSpeed distribution")
axes[0].set_xlabel("0 = same day, 4 = slow / not adopted")
df["Age"].clip(upper=120).plot.hist(bins=40, ax=axes[1], color="#ef7566")
axes[1].set_title("Age in months (clipped at 120)")
df["PhotoAmt"].clip(upper=12).plot.hist(bins=24, ax=axes[2], color="#efb43d")
axes[2].set_title("Photos per listing (clipped at 12)")
plt.tight_layout()
plt.show()
''')))

cells.append(("markdown", cell('''
## 2. Adoption-appeal model

We use pet attributes, breed and state identifiers, photo/video counts, and the listing text. The text is represented with word TF-IDF (1–2 grams); categorical fields are one-hot encoded. A logistic regression with L2 regularisation keeps the model small, interpretable, and cheap. The validation below is 5-fold stratified cross-validation; all features for a row stay in the same fold.
''')))

cells.append(("code", cell('''
CATEGORICAL = [
    "Type", "Breed1", "Breed2", "Gender", "Color1", "Color2", "Color3",
    "MaturitySize", "FurLength", "Vaccinated", "Dewormed", "Sterilized",
    "Health", "State",
]
NUMERIC = ["Age", "Quantity", "Fee", "VideoAmt", "PhotoAmt"]
ENGINEERED = ["desc_len", "desc_words", "desc_excl", "age_log", "fee_pos"]
TEXT = "Description"


def prepare_adoption_frame(raw: pd.DataFrame) -> pd.DataFrame:
    frame = raw.copy()
    for column in NUMERIC:
        frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0.0).astype(float)
    for column in CATEGORICAL:
        frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0).astype(int)
    frame[TEXT] = frame[TEXT].fillna("").astype(str)
    frame["desc_len"] = frame[TEXT].str.len()
    frame["desc_words"] = frame[TEXT].str.split().str.len().fillna(0)
    frame["desc_excl"] = frame[TEXT].str.count("!")
    frame["age_log"] = np.log1p(np.maximum(frame["Age"], 0))
    frame["fee_pos"] = (frame["Fee"] > 0).astype(int)
    return frame


def build_adoption_pipeline() -> Pipeline:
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
                    max_features=30_000, ngram_range=(1, 2), min_df=3,
                    sublinear_tf=True, stop_words="english",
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


X = prepare_adoption_frame(df)
y = target.to_numpy()
pipeline = build_adoption_pipeline()
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
proba = cross_val_predict(pipeline, X, y, cv=cv, method="predict_proba", n_jobs=5)[:, 1]
pred = (proba >= 0.5).astype(int)

adoption_metrics = {
    "roc_auc": roc_auc_score(y, proba),
    "average_precision": average_precision_score(y, proba),
    "brier": brier_score_loss(y, proba),
    "accuracy_0.5": accuracy_score(y, pred),
    "balanced_accuracy_0.5": balanced_accuracy_score(y, pred),
    "precision_0.5": precision_score(y, pred),
    "recall_0.5": recall_score(y, pred),
}
display(pd.DataFrame({"metric": list(adoption_metrics), "value": [round(v, 4) for v in adoption_metrics.values()]}))
print("Positive rate:", round(float(y.mean()), 4))
print()
print("Confusion matrix at 0.5:")
print(confusion_matrix(y, pred))

fpr, tpr, _ = roc_curve(y, proba)
fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].plot(fpr, tpr, color="#0e5960")
axes[0].plot([0, 1], [0, 1], "--", color="grey", linewidth=1)
axes[0].set_title("Adoption appeal ROC (5-fold)")
axes[0].set_xlabel("False positive rate")
axes[0].set_ylabel("True positive rate")
axes[1].hist(proba, bins=40, color="#efb43d")
axes[1].set_title("Distribution of out-of-fold appeal scores")
axes[1].set_xlabel("P(adopted within 30 days)")
plt.tight_layout()
plt.show()
''')))

cells.append(("code", cell('''
# Error analysis: does the model behave similarly for the groups a shelter might worry about?
check = pd.DataFrame({"y": y, "p": proba, "Age": df["Age"].to_numpy(), "Health": df["Health"].to_numpy()})
rows = []
for label, mask in [
    ("Age under 24 months", check["Age"] < 24),
    ("Age 24-71 months", (check["Age"] >= 24) & (check["Age"] < 72)),
    ("Age 72+ months", check["Age"] >= 72),
    ("Healthy listings", check["Health"] == 1),
    ("Health issue listing", check["Health"] > 1),
]:
    part = check[mask]
    rows.append({
        "slice": label, "n": len(part),
        "positive_rate": round(float(part["y"].mean()), 3),
        "auc": round(roc_auc_score(part["y"], part["p"]), 3) if part["y"].nunique() == 2 else float("nan"),
    })
display(pd.DataFrame(rows))
print("Caveat: these are historical Malaysian listings from 2019-2020; the model is not a donation predictor and should be recalibrated before any new deployment.")
''')))

cells.append(("markdown", cell('''
## 3. Ask optimizer: learning from a documented synthetic donor log

Real donor-level transaction data is not available for this hackathon, so the notebook uses a transparent simulation to test the decision logic. The simulator draws campaign-page contexts (pet appeal, sponsor match, donor segment, device, referrer, preference, prior average donation, campaign age) and randomly assigns one of five asks. It then samples donations from a probability function with context-dependent price sensitivity. The exact data-generating process is below so anyone can critique or replace it with a real pilot.

The product goal is to choose the ask with the highest **expected donation** in each context. The model is trained on the randomised log and evaluated on fresh simulated contexts. This is an offline evaluation in a known environment, not a causal estimate for real donors.
''')))

cells.append(("code", cell('''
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
ASK_CATEGORICAL = ["donor_segment", "device", "referrer", "pet_type"]
ASK_NUMERIC = [
    "pet_appeal", "sponsor_match", "hour_local", "preference_match",
    "prior_avg_donation", "campaign_age_days", "ask",
]
ASK_INTERACTIONS = [
    "ask_norm", "ask_x_appeal", "ask_x_returning", "ask_x_lapsed",
    "ask_x_pref", "ask_x_match", "ask_sq",
]


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.asarray(x, dtype=float)))


def sample_contexts(n, rng, pet_appeals=None):
    if pet_appeals is not None and len(pet_appeals) > 0:
        pet_appeal = rng.choice(np.asarray(pet_appeals, dtype=float), size=n, replace=True)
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


def donation_probability(ctx, ask):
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
    price_sensitivity = (
        0.95
        - 0.25 * appeal
        - 0.45 * (ctx["donor_segment"].to_numpy() == "returning").astype(float)
        - 0.15 * (ctx["donor_segment"].to_numpy() == "lapsed").astype(float)
        - 0.20 * ctx["preference_match"].to_numpy(dtype=float)
    )
    return sigmoid(base - price_sensitivity * (ask / 25.0))


def sample_donor_logs(n=60_000, seed=11, pet_appeals=None):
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


contexts = sample_contexts(20_000, np.random.default_rng(123))
rows = []
for ask in ASK_TIERS:
    p = donation_probability(contexts, ask)
    rows.append({"ask": ask, "mean_probability": round(float(p.mean()), 4), "revenue_per_session": round(float((p * ask).mean()), 4)})
display(pd.DataFrame(rows))
''')))

cells.append(("code", cell('''
def prepare_ask_frame(rows: pd.DataFrame) -> pd.DataFrame:
    frame = rows.copy()
    defaults = {
        "pet_appeal": 0.5, "sponsor_match": 0, "donor_segment": "new",
        "device": "desktop", "referrer": "campaign", "hour_local": 20,
        "pet_type": "dog", "preference_match": 0, "prior_avg_donation": 0.0,
        "campaign_age_days": 0,
    }
    for column, value in defaults.items():
        if column not in frame.columns:
            frame[column] = value
    for column in ASK_CATEGORICAL:
        frame[column] = frame[column].astype(str)
    for column in ASK_NUMERIC:
        frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0.0).astype(float)
    ask_norm = frame["ask"] / 25.0
    frame["ask_norm"] = ask_norm
    frame["ask_x_appeal"] = ask_norm * frame["pet_appeal"]
    frame["ask_x_returning"] = ask_norm * (frame["donor_segment"] == "returning").astype(float)
    frame["ask_x_lapsed"] = ask_norm * (frame["donor_segment"] == "lapsed").astype(float)
    frame["ask_x_pref"] = ask_norm * frame["preference_match"]
    frame["ask_x_match"] = ask_norm * frame["sponsor_match"]
    frame["ask_sq"] = ask_norm ** 2
    return frame


def build_ask_pipeline() -> Pipeline:
    pre = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), ASK_CATEGORICAL),
            ("num", StandardScaler(), ASK_NUMERIC + ASK_INTERACTIONS),
        ],
        sparse_threshold=0.0,
    )
    return Pipeline([
        ("pre", pre),
        ("clf", LogisticRegression(alpha=1.0, solver="lbfgs", max_iter=3000)),
    ])


logs = sample_donor_logs(60_000, seed=11)
X_ask = logs[CONTEXT_COLUMNS].copy()
X_ask["ask"] = logs["logged_ask"].astype(float)
X_ask = prepare_ask_frame(X_ask)
y_ask = logs["donated"].to_numpy()
X_train, X_test, y_train, y_test = train_test_split(X_ask, y_ask, test_size=0.2, random_state=7, stratify=y_ask)
ask_model = build_ask_pipeline()
ask_model.fit(X_train, y_train)
ask_proba = ask_model.predict_proba(X_test)[:, 1]
print("Donation rate in the synthetic log:", round(float(y_ask.mean()), 4))
print("Holdout ROC AUC:", round(float(roc_auc_score(y_test, ask_proba)), 4))
print("Holdout Brier:", round(float(brier_score_loss(y_test, ask_proba)), 4))
print("Positive rate in holdout:", round(float(y_test.mean()), 4))

# Offline policy evaluation against the known simulator.
eval_ctx = sample_contexts(10_000, np.random.default_rng(999))
true_matrix = np.column_stack([donation_probability(eval_ctx, ask) * ask for ask in ASK_TIERS])
fixed = {ask: float(true_matrix[:, j].mean()) for j, ask in enumerate(ASK_TIERS)}
oracle = float(true_matrix.max(axis=1).mean())
grid = []
for ask in ASK_TIERS:
    part = eval_ctx.copy()
    part["ask"] = float(ask)
    grid.append(part)
grid = prepare_ask_frame(pd.concat(grid, ignore_index=True))
probs = ask_model.predict_proba(grid)[:, 1].reshape(len(ASK_TIERS), len(eval_ctx)).T
chosen = (probs * np.asarray(ASK_TIERS)[None, :]).argmax(axis=1)
learned = float(true_matrix[np.arange(len(eval_ctx)), chosen].mean())

policy = pd.DataFrame([
    {"policy": "random ask", "expected_revenue_per_session": float(true_matrix.mean())},
    *[{"policy": "fixed $" + str(ask), "expected_revenue_per_session": round(value, 4)} for ask, value in fixed.items()],
    {"policy": "learned optimizer", "expected_revenue_per_session": round(learned, 4)},
    {"policy": "oracle (known DGP)", "expected_revenue_per_session": round(oracle, 4)},
])
display(policy)
print("Uplift vs fixed $25:", round(100 * (learned / fixed[25] - 1), 2), "%")
print("Uplift vs best fixed ask:", round(100 * (learned / max(fixed.values()) - 1), 2), "%")
print("Chosen asks:", {int(ask): int((chosen == j).sum()) for j, ask in enumerate(ASK_TIERS)})

fig, ax = plt.subplots(figsize=(7.5, 3.8))
ax.bar(policy["policy"], policy["expected_revenue_per_session"], color=["#c9d6df", "#9ec5d8", "#9ec5d8", "#9ec5d8", "#9ec5d8", "#9ec5d8", "#2f7f9f", "#13556e"])
ax.set_ylabel("Expected donation revenue per session (USD)")
ax.set_title("Synthetic offline policy evaluation")
ax.tick_params(axis="x", rotation=35)
plt.tight_layout()
plt.show()
''')))

cells.append(("markdown", cell('''
## 4. Abuse filter for sponsor-matched actions

A sponsor match is only paid for an action that passes server-side limits and an abuse screen. The synthetic log below contains legitimate actions and three bot styles: obvious, stealth, and human-like responses, with client-observable timing and volume features. The filter is logistic regression so the team can explain and replace features as real server-side telemetry becomes available. It is a first pass, not an adversarial guarantee.
''')))

cells.append(("code", cell('''
ABUSE_RAW = ["dwell_ms", "actions_last_24h", "seconds_since_last_action", "copy_succeeded", "new_visitor", "is_webdriver"]


def sample_action_events(n=12_000, seed=23):
    rng = np.random.default_rng(seed)
    n_bot = int(round(0.22 * n))
    n_legit = n - n_bot
    n_obvious = int(round(0.35 * n_bot))
    n_stealth = int(round(0.45 * n_bot))
    n_mimic = n_bot - n_obvious - n_stealth

    def human_frame(size):
        return pd.DataFrame({
            "dwell_ms": rng.lognormal(np.log(8000), 0.80, size).round(1),
            "actions_last_24h": (rng.poisson(1.2, size) + (rng.random(size) < 0.05) * rng.integers(3, 8, size)).astype(float),
            "seconds_since_last_action": rng.lognormal(np.log(300), 1.0, size).round(2),
            "copy_succeeded": rng.binomial(1, 0.70, size).astype(float),
            "new_visitor": rng.binomial(1, 0.50, size).astype(float),
            "is_webdriver": np.zeros(size, dtype=float),
        })

    def make(kind, size):
        if kind == "legit":
            out = human_frame(size)
        elif kind == "obvious":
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
        else:
            out = human_frame(size)
            out["is_webdriver"] = rng.binomial(1, 0.05, size).astype(float)
        out["is_bot"] = 0 if kind == "legit" else 1
        return out

    out = pd.concat([make("legit", n_legit), make("obvious", n_obvious), make("stealth", n_stealth), make("mimic", n_mimic)], ignore_index=True)
    return out.sample(frac=1.0, random_state=seed).reset_index(drop=True)


def prepare_abuse(events):
    frame = events.copy()
    for column in ABUSE_RAW:
        frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0.0).astype(float)
    dwell = np.maximum(frame["dwell_ms"], 1.0)
    actions = np.maximum(frame["actions_last_24h"], 0.0)
    frame["dwell_per_action"] = dwell / (actions + 1.0)
    frame["action_rate"] = actions / (1.0 + np.maximum(frame["seconds_since_last_action"], 0.0) / 3600.0)
    for column in ["dwell_ms", "dwell_per_action", "action_rate", "actions_last_24h", "seconds_since_last_action"]:
        frame[column] = np.log1p(np.maximum(frame[column].to_numpy(dtype=float), 0.0))
    return frame


events = sample_action_events()
y_abuse = events["is_bot"].to_numpy()
X_abuse = prepare_abuse(events)
Xa_train, Xa_test, ya_train, ya_test = train_test_split(X_abuse, y_abuse, test_size=0.2, random_state=13, stratify=y_abuse)
abuse_model = Pipeline([
    ("impute", SimpleImputer(strategy="median")),
    ("scale", StandardScaler()),
    ("clf", LogisticRegression(alpha=1.0, solver="lbfgs", max_iter=2000)),
])
abuse_model.fit(Xa_train, ya_train)
abuse_proba = abuse_model.predict_proba(Xa_test)[:, 1]
threshold = 0.80
abuse_pred = (abuse_proba >= threshold).astype(int)
abuse_metrics = {
    "rows": len(events),
    "bot_share": round(float(y_abuse.mean()), 4),
    "holdout_roc_auc": round(float(roc_auc_score(ya_test, abuse_proba)), 4),
    "precision_at_0.80": round(float(precision_score(ya_test, abuse_pred, zero_division=0)), 4),
    "recall_at_0.80": round(float(recall_score(ya_test, abuse_pred, zero_division=0)), 4),
}
display(pd.DataFrame({"metric": list(abuse_metrics), "value": list(abuse_metrics.values())}))
fpr, tpr, _ = roc_curve(ya_test, abuse_proba)
fig, ax = plt.subplots(figsize=(5.2, 4.2))
ax.plot(fpr, tpr, color="#ef7566")
ax.set_title("Synthetic abuse-filter ROC")
ax.set_xlabel("False positive rate")
ax.set_ylabel("True positive rate")
plt.tight_layout()
plt.show()
print("These metrics are synthetic. Production must add server-side rate limits, account reputation, payment-risk signals, sponsor caps, and human review.")
''')))

cells.append(("markdown", cell('''
## 5. Unit economics and what is actually real

The adoption model is trained on real historical profiles. The donation and abuse results come from the synthetic processes above. The cost example below therefore uses the simulated expected revenue per campaign-page session; it is a way to show the cost structure, not a revenue forecast.
''')))

cells.append(("code", cell('''
sessions = 1000
expected_per_session = learned
# Expected donation count = mean true probability of the chosen ask.
chosen_probs = np.column_stack([donation_probability(eval_ctx, ask) for ask in ASK_TIERS])[np.arange(len(eval_ctx)), chosen]
expected_donations = sessions * float(chosen_probs.mean())
revenue = sessions * expected_per_session
fees = expected_donations * 0.30 + revenue * 0.029
costs = pd.DataFrame([
    {"line": "Hosting (HF Spaces free CPU tier)", "usd": 0.00},
    {"line": "Paid AI API calls", "usd": 0.00},
    {"line": "CPU inference (1,000 sessions)", "usd": 0.01},
    {"line": "Payment processing fees (simulated)", "usd": round(fees, 2)},
    {"line": "Total monthly cost", "usd": round(fees + 0.01, 2)},
])
display(costs)
print("Simulated expected donations for 1,000 campaign-page sessions:", round(expected_donations, 1))
print("Simulated expected donation revenue:", round(revenue, 2), "USD")
print("Simulated net after processing fees:", round(revenue - fees - 0.01, 2), "USD")
print("Sponsor matches are additional and are capped by the sponsor pool; they are not included above.")
''')))

cells.append(("markdown", cell('''
## 6. What is in the app

The repository contains a FastAPI server and a dependency-free browser UI. Runtime endpoints include:

- **GET /api/pets** — relays, model scores, live totals.
- **POST /api/campaigns** — scores a new pet profile, writes a relay and returns the model explanation.
- **GET /api/campaigns/{id}/asks** — context-specific ask suggestions from the optimizer.
- **POST /api/donations** — a clearly labelled simulated checkout entry in the SQLite ledger.
- **POST /api/actions** — abuse screen, per-session daily cap, sponsor budget cap, then a $0.25 match.
- **GET /api/impact** — ledger, sponsor pool, model card and the illustrative cost example.
- **POST /api/reset** — restores the demo.

No endpoint calls an external model or stores real payment details. The runtime models are under 10 MB and inference takes milliseconds on a CPU. This is what makes a near-zero-cost deployment credible for PetFinder.my, shelters, and individual rescuers.

## 7. Limitations and responsible use

- Adoption speed is a historical screening signal, not a promise and not donation behaviour. The 2019-2020 data may not match 2027 listings.
- Text and tabular attributes are used; images are not. A separate image model would add cost and bias risk.
- Donor and abuse models are validated in documented synthetic environments. A real pilot needs consent, privacy review, temporal validation, and probably randomisation before anyone acts on the ask policy.
- A production payment flow needs a licensed processor, KYC for recipients, tax handling, refund handling, and fraud escalation. The demo intentionally simulates all of this.
- The abuse filter is a seed, not a moat. Server-side rate limits and sponsor caps are part of the design for that reason.
- The system does not scrape PetFinder.my and does not copy live listings. Demo profiles are fictional.

**Reproducibility:** install the repository requirements, run the training scripts, and start the app. The training script paths and random seeds match this notebook (5-fold adoption CV; synthetic log seed 11; action log seed 23). The public historical data is the PetFinder.my Adoption Prediction corpus; a mirror is linked in the download cell. Label mappings used by the UI come from the same historical competition.
''')))

nb = nbf.v4.new_notebook()
nb["cells"] = [nbf.v4.new_markdown_cell(src) if kind == "markdown" else nbf.v4.new_code_cell(src) for kind, src in cells]
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.14"},
}
OUT.parent.mkdir(parents=True, exist_ok=True)
nbf.write(nb, str(OUT))
print("wrote", OUT, "with", len(nb["cells"]), "cells")
