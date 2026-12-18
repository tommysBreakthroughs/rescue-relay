"""Business logic for Rescue Relay: scoring, campaigns, donations and actions."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from . import store
from .config import (
    CPU_INFERENCE_USD_PER_1000_SESSIONS, CURRENCY, HOSTING_USD_PER_MONTH,
    MATCH_PER_ACTION, MAX_ACTIONS_PER_SESSION_DAY, PAID_API_USD_PER_1000_SESSIONS,
    PAYMENT_FEE_FIXED_USD, PAYMENT_FEE_PCT, SPONSOR_NAME, SPONSOR_POOL_TOTAL,
)
from .registry import get_registry
from .sample_data import (
    SAMPLE_FORM, SAMPLE_PETS, SEED_ACTION_COUNTS, SEED_BLOCKED, SEED_DONATIONS,
)

PET_TYPE_TO_INT = {"dog": 1, "cat": 2}
GENDER_TO_INT = {"male": 1, "female": 2, "mixed": 3}
HEALTH_TO_INT = {"healthy": 1, "minor": 2, "unhealthy": 3}
YESNO_TO_INT = {"yes": 1, "no": 2, "not_sure": 3}
SIZE_TO_INT = {"small": 1, "medium": 2, "large": 3, "extra_large": 4}
FUR_TO_INT = {"short": 1, "medium": 2, "long": 3}


def _now() -> str:
    return store.now_iso()


def profile_to_raw(profile: dict[str, Any]) -> dict[str, Any]:
    return {
        "Type": PET_TYPE_TO_INT.get(profile.get("pet_type"), 1),
        "Age": int(profile.get("age_months", 12)),
        "Breed1": int(profile.get("breed_id", 0)),
        "Breed2": 0,
        "Gender": GENDER_TO_INT.get(profile.get("gender"), 3),
        "Color1": 1, "Color2": 0, "Color3": 0,
        "MaturitySize": SIZE_TO_INT.get(profile.get("maturity_size"), 2),
        "FurLength": FUR_TO_INT.get(profile.get("fur_length"), 1),
        "Vaccinated": YESNO_TO_INT.get(profile.get("vaccinated"), 3),
        "Dewormed": YESNO_TO_INT.get(profile.get("dewormed"), 3),
        "Sterilized": YESNO_TO_INT.get(profile.get("sterilized"), 3),
        "Health": HEALTH_TO_INT.get(profile.get("health"), 1),
        "Quantity": int(profile.get("quantity", 1)),
        "Fee": float(profile.get("fee", 0)),
        "State": int(profile.get("state_id", 41326)),
        "VideoAmt": int(profile.get("videos", 0)),
        "PhotoAmt": int(profile.get("photos", 1)),
        "Description": str(profile.get("description", "")).strip(),
        "_name": str(profile.get("name", "Unnamed pet")).strip(),
    }


def _priority(raw: dict[str, Any], appeal: float) -> float:
    urgency = min(max(float(raw.get("Age", 0)) / 24.0, 0.0), 1.0)
    health_risk = 0.15 if int(raw.get("Health", 1)) > 1 else 0.0
    return round(min(1.0, max(0.0, 0.70 * (1.0 - appeal) + 0.25 * urgency + health_risk)), 4)


def _priority_label(priority: float) -> str:
    if priority >= 0.55:
        return "High priority"
    if priority >= 0.40:
        return "Medium priority"
    return "Routine"


def _labels(profile: dict[str, Any]) -> dict[str, str]:
    reg = get_registry()
    pet_type_int = PET_TYPE_TO_INT.get(profile.get("pet_type"), 1)
    breed = reg.breed_labels.get(int(profile.get("breed_id", 0) or 0), "Mixed / other breed")
    state = reg.state_labels.get(int(profile.get("state_id", 0) or 0), "Malaysia")
    return {
        "pet_type_label": "Dog" if pet_type_int == 1 else "Cat",
        "breed_label": breed,
        "state_label": state,
        "cover_emoji": profile.get("cover_emoji") or ("🐶" if pet_type_int == 1 else "🐱"),
    }


def build_story(profile: dict[str, Any]) -> str:
    name = str(profile.get("name") or "This pet").strip()
    age = int(profile.get("age_months", 0))
    labels = _labels(profile)
    desc = str(profile.get("description") or "").strip()
    if len(desc) > 300:
        desc = desc[:297].rsplit(" ", 1)[0] + "…"
    purpose = str(profile.get("purpose") or "urgent care").strip()
    org = str(profile.get("organization") or "a local rescue partner").strip()
    return (
        f"{name} is a {age}-month-old {labels['breed_label'].lower()} ({labels['pet_type_label'].lower()}) "
        f"currently supported by {org}. {desc} Your donation and every verified relay action help cover {purpose}. "
        "Every gift is simulated in this demo and tracked in the transparent ledger."
    )


def score_pet(profile: dict[str, Any]) -> dict[str, Any]:
    raw = profile_to_raw(profile)
    reg = get_registry()
    scored = reg.score_adoption(raw)
    priority = _priority(raw, scored["appeal"])
    labels = _labels(profile)
    return {
        "appeal": scored["appeal"],
        "appeal_pct": scored["appeal_pct"],
        "priority": priority,
        "priority_label": _priority_label(priority),
        "drivers": scored["drivers"],
        "model_version": scored["adoption_meta"].get("trained_at", ""),
        **labels,
    }


def _campaign_row_to_dict(row: dict[str, Any]) -> dict[str, Any]:
    profile = json.loads(row["profile_json"])
    labels = _labels(profile)
    total = float(row["donations_total"]) + float(row["sponsor_total"])
    goal = float(row["goal_usd"]) or 1.0
    created = row["created_at"]
    try:
        created_dt = datetime.fromisoformat(created)
        age_days = max(0, (datetime.now(timezone.utc) - created_dt).days)
    except Exception:
        age_days = 0
    return {
        **{k: row[k] for k in (
            "id", "name", "pet_type", "breed_id", "age_months", "goal_usd", "purpose",
            "organization", "story", "appeal", "priority", "created_at", "donations_total",
            "sponsor_total", "donor_count", "action_count", "blocked_action_count",
        )},
        "profile": profile,
        "drivers": json.loads(row["drivers_json"]),
        "priority_label": _priority_label(float(row["priority"])),
        "total_raised": round(total, 2),
        "progress_pct": round(min(100.0, 100.0 * total / goal), 1),
        "appeal_pct": round(float(row["appeal"]) * 100.0, 1),
        "age_days": age_days,
        "currency": CURRENCY,
        "simulated_payments": True,
        **labels,
    }


def get_campaign(campaign_id: str) -> dict[str, Any] | None:
    row = store.get_campaign(campaign_id)
    return _campaign_row_to_dict(row) if row else None


def list_campaigns() -> list[dict[str, Any]]:
    return [_campaign_row_to_dict(row) for row in store.list_campaigns()]


def create_campaign(payload: dict[str, Any]) -> dict[str, Any]:
    profile = {k: payload.get(k) for k in [
        "name", "pet_type", "breed_id", "age_months", "gender", "health", "vaccinated",
        "dewormed", "sterilized", "fee", "photos", "videos", "state_id", "maturity_size",
        "fur_length", "quantity", "description",
    ]}
    profile["name"] = str(payload.get("name") or "Unnamed pet").strip()[:60]
    profile["description"] = str(payload.get("description") or "").strip()[:2000]
    profile["cover_emoji"] = "🐶" if profile.get("pet_type") == "dog" else "🐱"
    profile["purpose"] = str(payload.get("purpose") or "urgent care").strip()[:120]
    profile["organization"] = str(payload.get("organization") or "Local rescue partner").strip()[:120]
    scored = score_pet(profile)
    record = {
        "id": store.new_id("campaign"),
        "name": profile["name"],
        "pet_type": profile["pet_type"],
        "breed_id": int(profile["breed_id"]),
        "age_months": int(profile["age_months"]),
        "profile": profile,
        "goal_usd": float(payload.get("goal_usd") or 300),
        "purpose": profile["purpose"],
        "organization": profile["organization"],
        "story": build_story(profile),
        "appeal": scored["appeal"],
        "priority": scored["priority"],
        "drivers": scored["drivers"],
        "created_at": _now(),
    }
    store.insert_campaign(record)
    return get_campaign(record["id"])  # type: ignore[return-value]


def seed_demo(force: bool = False) -> None:
    if not force:
        existing = store.list_campaigns()
        if existing:
            return
    store.init_db()
    reg = get_registry()
    by_id: dict[str, dict[str, Any]] = {}
    for pet in SAMPLE_PETS:
        profile = {**pet}
        profile["purpose"] = pet.get("purpose")
        profile["organization"] = pet.get("organization")
        scored = score_pet(profile)
        record = {
            "id": pet["id"], "name": pet["name"], "pet_type": pet["pet_type"],
            "breed_id": pet["breed_id"], "age_months": pet["age_months"],
            "profile": profile, "goal_usd": pet["goal_usd"], "purpose": pet["purpose"],
            "organization": pet["organization"], "story": build_story(profile),
            "appeal": scored["appeal"], "priority": scored["priority"],
            "drivers": scored["drivers"], "created_at": _now(),
        }
        store.insert_campaign(record)
        by_id[pet["id"]] = record
    for campaign_id, amount, donor, message in SEED_DONATIONS:
        store.insert_donation({
            "id": store.new_id("don"), "campaign_id": campaign_id, "amount_usd": amount,
            "donor_name": donor, "message": message, "created_at": _now(),
        })
    for campaign_id, n in SEED_ACTION_COUNTS.items():
        for i in range(n):
            store.insert_action({
                "id": store.new_id("act"), "campaign_id": campaign_id, "session_id": "demo-seed",
                "action_type": "share", "approved": True, "sponsor_amount": MATCH_PER_ACTION,
                "abuse_score": 0.08, "event": {"seed": True, "i": i}, "created_at": _now(),
            })
    for campaign_id, n in SEED_BLOCKED.items():
        for _ in range(n):
            store.insert_action({
                "id": store.new_id("act"), "campaign_id": campaign_id, "session_id": "demo-seed",
                "action_type": "share", "approved": False, "sponsor_amount": 0.0,
                "abuse_score": 0.93, "event": {"seed": True, "blocked": True}, "created_at": _now(),
            })


def reset_demo() -> None:
    store.init_db()
    store.clear_db()
    seed_demo(force=True)


def donate(campaign_id: str, amount_usd: float, donor_name: str, message: str) -> dict[str, Any]:
    if store.get_campaign(campaign_id) is None:
        raise KeyError(campaign_id)
    donor_name = (donor_name or "Anonymous friend").strip()[:60] or "Anonymous friend"
    message = (message or "").strip()[:240]
    record = {
        "id": store.new_id("don"),
        "campaign_id": campaign_id,
        "amount_usd": round(float(amount_usd), 2),
        "donor_name": donor_name,
        "message": message,
        "created_at": _now(),
    }
    store.insert_donation(record)
    return get_campaign(campaign_id)  # type: ignore[return-value]


def asks_for_campaign(campaign: dict[str, Any], query: dict[str, Any]) -> dict[str, Any]:
    reg = get_registry()
    remaining = store.sponsor_remaining()
    segment = str(query.get("donor_segment") or "new")
    if segment not in {"new", "returning", "lapsed"}:
        segment = "new"
    device = str(query.get("device") or "desktop")
    if device not in {"desktop", "mobile", "tablet"}:
        device = "desktop"
    referrer = str(query.get("referrer") or "campaign")
    if referrer not in {"campaign", "social", "email", "direct"}:
        referrer = "campaign"
    context = {
        "pet_appeal": float(campaign["appeal"]),
        "sponsor_match": 1 if remaining >= MATCH_PER_ACTION else 0,
        "donor_segment": segment,
        "device": device,
        "referrer": referrer,
        "hour_local": int(query.get("hour_local") or datetime.now().hour),
        "pet_type": campaign["pet_type"],
        "preference_match": int(str(query.get("preference_match") or "0") in {"1", "true", "True"}),
        "prior_avg_donation": max(0.0, float(query.get("prior_avg_donation") or 0)),
        "campaign_age_days": int(campaign.get("age_days") or 0),
    }
    return {
        "context": context,
        "suggestions": reg.asks(context),
        "sponsor_match": context["sponsor_match"],
        "currency": CURRENCY,
    }


def record_action(campaign_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    campaign = store.get_campaign(campaign_id)
    if campaign is None:
        raise KeyError(campaign_id)
    session_id = str(payload.get("session_id") or "anonymous")[:80]
    event = {
        "dwell_ms": float(payload.get("dwell_ms") or 0),
        "actions_last_24h": float(payload.get("actions_last_24h") or 0),
        "seconds_since_last_action": float(payload.get("seconds_since_last_action") or 3600),
        "copy_succeeded": float(payload.get("copy_succeeded") or 0),
        "new_visitor": float(payload.get("new_visitor") or 1),
        "is_webdriver": float(payload.get("is_webdriver") or 0),
    }
    reg = get_registry()
    score = reg.abuse_score(event)
    approved = True
    reason = "approved"
    if score >= float(reg.abuse_meta.get("threshold", 0.8)):
        approved, reason = False, "abuse_filter"
    elif store.approved_actions_today(session_id) >= MAX_ACTIONS_PER_SESSION_DAY:
        approved, reason = False, "daily_limit"
    elif store.sponsor_remaining() < MATCH_PER_ACTION:
        approved, reason = False, "sponsor_budget_exhausted"
    record = {
        "id": store.new_id("act"), "campaign_id": campaign_id, "session_id": session_id,
        "action_type": str(payload.get("action_type") or "share")[:30], "approved": approved,
        "sponsor_amount": MATCH_PER_ACTION if approved else 0.0, "abuse_score": score,
        "event": event, "created_at": _now(),
    }
    store.insert_action(record)
    return {
        "accepted": approved,
        "reason": reason,
        "abuse_score": round(score, 4),
        "sponsor_amount": record["sponsor_amount"],
        "sponsor_remaining": store.sponsor_remaining(),
        "campaign": _campaign_row_to_dict(store.get_campaign(campaign_id)),  # type: ignore[arg-type]
    }


def _cost_model() -> dict[str, Any]:
    reg = get_registry()
    ask = reg.ask_meta
    sessions = 1000
    revenue = float(ask.get("learned_policy_revenue_per_session", 0.0)) * sessions
    donations = float(ask.get("learned_policy_donation_rate", 0.0)) * sessions
    fees = donations * PAYMENT_FEE_FIXED_USD + revenue * PAYMENT_FEE_PCT
    inference = CPU_INFERENCE_USD_PER_1000_SESSIONS
    hosting = HOSTING_USD_PER_MONTH
    total_cost = hosting + inference + fees
    return {
        "basis": "Illustrative simulator-based example, not a forecast.",
        "sessions": sessions,
        "expected_donations": round(donations, 1),
        "expected_donation_revenue_usd": round(revenue, 2),
        "payment_fees_usd": round(fees, 2),
        "hosting_usd_per_month": hosting,
        "paid_api_usd_per_1000_sessions": PAID_API_USD_PER_1000_SESSIONS,
        "cpu_inference_usd_per_1000_sessions": inference,
        "total_cost_usd": round(total_cost, 2),
        "net_usd": round(revenue - total_cost, 2),
        "note": "Donor revenue is simulated with the ask-optimizer log and the public DGP; sponsor matches are additional and not included here.",
    }


def impact() -> dict[str, Any]:
    reg = get_registry()
    totals = store.impact_totals()
    return {
        **totals,
        "currency": CURRENCY,
        "sponsor_name": SPONSOR_NAME,
        "match_per_action": MATCH_PER_ACTION,
        "ledger": store.ledger(40),
        "cost_model": _cost_model(),
        "model_card": reg.model_card(),
        "payment_mode": "simulated",
        "payment_note": "No real payments are processed. A production deployment would connect a payment processor and verified payout rails.",
    }


def form_options() -> dict[str, Any]:
    reg = get_registry()
    return {
        "breeds_by_type": reg.breeds_by_type,
        "states": reg.states,
        "sample_form": SAMPLE_FORM,
        "currency": CURRENCY,
        "sponsor_match": MATCH_PER_ACTION,
    }
