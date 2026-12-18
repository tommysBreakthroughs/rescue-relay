"""Configuration and paths for Rescue Relay."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
DATA_DIR = ROOT / "data"
LABELS_DIR = DATA_DIR / "labels"

CURRENCY = "USD"
SPONSOR_POOL_TOTAL = 5000.0
SPONSOR_NAME = "Bramble & Bone Pet Supplies (demo sponsor)"
MATCH_PER_ACTION = 0.25
MAX_ACTIONS_PER_SESSION_DAY = 5
DONATION_MIN = 1.0
DONATION_MAX = 5000.0
DEFAULT_DB = "/tmp/rescue_relay.db"
APP_NAME = "Rescue Relay"
APP_VERSION = "0.1.0"

# Illustrative unit-economics assumptions.  These are simulator values, not a
# forecast; the writeup keeps them labelled as such.
HOSTING_USD_PER_MONTH = 0.0   # Hugging Face Spaces free CPU tier (optional $5 VM)
PAID_API_USD_PER_1000_SESSIONS = 0.0
CPU_INFERENCE_USD_PER_1000_SESSIONS = 0.01
PAYMENT_FEE_PCT = 0.029
PAYMENT_FEE_FIXED_USD = 0.30
