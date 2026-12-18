import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("RESCUE_RELAY_DB", str(tmp_path / "test.db"))
    from app.main import app
    with TestClient(app) as test_client:
        yield test_client


PET_PAYLOAD = {
    "name": "Nova", "pet_type": "dog", "breed_id": 307, "age_months": 18,
    "gender": "female", "health": "healthy", "vaccinated": "yes",
    "dewormed": "yes", "sterilized": "no", "fee": 0, "photos": 4,
    "videos": 0, "state_id": 41326, "maturity_size": "medium",
    "fur_length": "short", "quantity": 1,
    "description": "Nova is a friendly young dog who loves long walks and meeting people.",
    "goal_usd": 400, "purpose": "vaccines and food", "organization": "Test Rescue",
}
