"""SQLite persistence for campaigns, donations and sponsor-matched actions."""
from __future__ import annotations

import json
import os
import secrets
import sqlite3
from datetime import datetime, timezone
from typing import Any

from .config import DEFAULT_DB, SPONSOR_POOL_TOTAL

SCHEMA = """
CREATE TABLE IF NOT EXISTS campaigns (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    pet_type TEXT NOT NULL,
    breed_id INTEGER NOT NULL,
    age_months INTEGER NOT NULL,
    profile_json TEXT NOT NULL,
    goal_usd REAL NOT NULL,
    purpose TEXT NOT NULL,
    organization TEXT NOT NULL,
    story TEXT NOT NULL,
    appeal REAL NOT NULL,
    priority REAL NOT NULL,
    drivers_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS donations (
    id TEXT PRIMARY KEY,
    campaign_id TEXT NOT NULL,
    amount_usd REAL NOT NULL,
    donor_name TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (campaign_id) REFERENCES campaigns(id)
);
CREATE TABLE IF NOT EXISTS actions (
    id TEXT PRIMARY KEY,
    campaign_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    action_type TEXT NOT NULL,
    approved INTEGER NOT NULL,
    sponsor_amount REAL NOT NULL,
    abuse_score REAL NOT NULL,
    event_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (campaign_id) REFERENCES campaigns(id)
);
CREATE INDEX IF NOT EXISTS idx_donations_campaign ON donations(campaign_id);
CREATE INDEX IF NOT EXISTS idx_actions_campaign ON actions(campaign_id);
CREATE INDEX IF NOT EXISTS idx_actions_session ON actions(session_id, created_at);
"""


def db_path() -> str:
    return os.environ.get("RESCUE_RELAY_DB", DEFAULT_DB)


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path(), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def new_id(prefix: str = "id") -> str:
    return f"{prefix}_{secrets.token_hex(6)}"


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


def clear_db() -> None:
    with connect() as conn:
        conn.execute("DELETE FROM actions")
        conn.execute("DELETE FROM donations")
        conn.execute("DELETE FROM campaigns")


def _totals_subqueries() -> str:
    return """
        (SELECT COALESCE(SUM(amount_usd), 0) FROM donations d WHERE d.campaign_id = c.id) AS donations_total,
        (SELECT COALESCE(SUM(sponsor_amount), 0) FROM actions a WHERE a.campaign_id = c.id AND a.approved = 1) AS sponsor_total,
        (SELECT COUNT(*) FROM donations d WHERE d.campaign_id = c.id) AS donor_count,
        (SELECT COUNT(*) FROM actions a WHERE a.campaign_id = c.id AND a.approved = 1) AS action_count,
        (SELECT COUNT(*) FROM actions a WHERE a.campaign_id = c.id AND a.approved = 0) AS blocked_action_count
    """


def insert_campaign(record: dict[str, Any]) -> None:
    with connect() as conn:
        conn.execute(
            """INSERT INTO campaigns
            (id, name, pet_type, breed_id, age_months, profile_json, goal_usd,
             purpose, organization, story, appeal, priority, drivers_json, created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                record["id"], record["name"], record["pet_type"], int(record["breed_id"]),
                int(record["age_months"]), json.dumps(record["profile"]), float(record["goal_usd"]),
                record["purpose"], record["organization"], record["story"],
                float(record["appeal"]), float(record["priority"]),
                json.dumps(record["drivers"]), record["created_at"],
            ),
        )


def list_campaigns() -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            f"SELECT c.*, {_totals_subqueries()} FROM campaigns c ORDER BY c.priority DESC, c.created_at DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def get_campaign(campaign_id: str) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute(
            f"SELECT c.*, {_totals_subqueries()} FROM campaigns c WHERE c.id = ?", (campaign_id,)
        ).fetchone()
    return dict(row) if row else None


def insert_donation(record: dict[str, Any]) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO donations (id, campaign_id, amount_usd, donor_name, message, created_at) VALUES (?,?,?,?,?,?)",
            (record["id"], record["campaign_id"], float(record["amount_usd"]),
             record["donor_name"], record["message"], record["created_at"]),
        )


def insert_action(record: dict[str, Any]) -> None:
    with connect() as conn:
        conn.execute(
            """INSERT INTO actions
            (id, campaign_id, session_id, action_type, approved, sponsor_amount, abuse_score, event_json, created_at)
            VALUES (?,?,?,?,?,?,?,?,?)""",
            (
                record["id"], record["campaign_id"], record["session_id"], record["action_type"],
                1 if record["approved"] else 0, float(record["sponsor_amount"]), float(record["abuse_score"]),
                json.dumps(record["event"]), record["created_at"],
            ),
        )


def approved_actions_today(session_id: str) -> int:
    day = datetime.now(timezone.utc).date().isoformat()
    with connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS n FROM actions WHERE session_id = ? AND approved = 1 AND substr(created_at, 1, 10) = ?",
            (session_id, day),
        ).fetchone()
    return int(row["n"])


def sponsor_spent() -> float:
    with connect() as conn:
        row = conn.execute("SELECT COALESCE(SUM(sponsor_amount), 0) AS s FROM actions WHERE approved = 1").fetchone()
    return float(row["s"])


def sponsor_remaining() -> float:
    return max(0.0, float(SPONSOR_POOL_TOTAL) - sponsor_spent())


def ledger(limit: int = 60) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT 'donation' AS kind, d.id AS id, d.campaign_id AS campaign_id, d.amount_usd AS amount,
                   d.donor_name AS who, d.created_at AS created_at, c.name AS pet_name
            FROM donations d JOIN campaigns c ON c.id = d.campaign_id
            UNION ALL
            SELECT 'sponsor_match' AS kind, a.id AS id, a.campaign_id AS campaign_id, a.sponsor_amount AS amount,
                   'Verified relay action' AS who, a.created_at AS created_at, c.name AS pet_name
            FROM actions a JOIN campaigns c ON c.id = a.campaign_id
            WHERE a.approved = 1 AND a.sponsor_amount > 0
            ORDER BY created_at DESC LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
    return [dict(row) for row in rows]


def impact_totals() -> dict[str, Any]:
    with connect() as conn:
        donations = conn.execute("SELECT COALESCE(SUM(amount_usd),0) AS s, COUNT(*) AS n FROM donations").fetchone()
        sponsor = conn.execute("SELECT COALESCE(SUM(sponsor_amount),0) AS s FROM actions WHERE approved = 1").fetchone()
        approved = conn.execute("SELECT COUNT(*) AS n FROM actions WHERE approved = 1").fetchone()
        blocked = conn.execute("SELECT COUNT(*) AS n FROM actions WHERE approved = 0").fetchone()
        campaigns = conn.execute("SELECT COUNT(*) AS n FROM campaigns").fetchone()
    return {
        "donations_total": float(donations["s"]),
        "donations_count": int(donations["n"]),
        "sponsor_total": float(sponsor["s"]),
        "sponsor_pool_total": float(SPONSOR_POOL_TOTAL),
        "sponsor_remaining": sponsor_remaining(),
        "approved_actions": int(approved["n"]),
        "blocked_actions": int(blocked["n"]),
        "campaigns": int(campaigns["n"]),
        "total_raised": float(donations["s"]) + float(sponsor["s"]),
    }
