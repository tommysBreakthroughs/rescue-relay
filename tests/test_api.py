from tests.conftest import PET_PAYLOAD


def test_health_and_seed(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["payment_mode"] == "simulated"
    pets = client.get("/api/pets").json()["campaigns"]
    assert len(pets) == 6
    assert all(0 <= p["appeal"] <= 1 for p in pets)
    assert all(0 <= p["priority"] <= 1 for p in pets)
    assert all("appeal_pct" in p for p in pets)


def test_score_endpoint_returns_drivers(client):
    response = client.post("/api/score", json=PET_PAYLOAD)
    assert response.status_code == 200
    score = response.json()["score"]
    assert 0 <= score["appeal"] <= 1
    assert score["drivers"]
    assert score["priority_label"] in {"High priority", "Medium priority", "Routine"}


def test_create_campaign_and_ask_optimizer(client):
    response = client.post("/api/campaigns", json=PET_PAYLOAD)
    assert response.status_code == 201
    campaign = response.json()["campaign"]
    assert campaign["name"] == "Nova"
    assert campaign["goal_usd"] == 400
    response = client.get("/api/campaigns/" + campaign["id"] + "/asks?donor_segment=returning&prior_avg_donation=25")
    assert response.status_code == 200
    suggestions = response.json()["suggestions"]
    assert len(suggestions) == 5
    assert sum(1 for s in suggestions if s["recommended"]) == 1
    assert suggestions[0]["expected_value"] >= suggestions[-1]["expected_value"]


def test_donation_is_recorded_in_ledger(client):
    before = client.get("/api/pets/demo-mochi").json()["campaign"]["donations_total"]
    response = client.post("/api/donations", json={
        "campaign_id": "demo-mochi", "amount_usd": 37.5,
        "donor_name": "Test Donor", "message": "For vaccines",
    })
    assert response.status_code == 200
    body = response.json()
    assert body["simulated"] is True
    assert body["campaign"]["donations_total"] == before + 37.5


def test_verified_action_and_bot_rejection(client):
    human = {
        "campaign_id": "demo-mochi", "session_id": "unit-human", "action_type": "share",
        "dwell_ms": 8000, "actions_last_24h": 0, "seconds_since_last_action": 600,
        "copy_succeeded": 1, "new_visitor": 1, "is_webdriver": 0,
    }
    response = client.post("/api/actions", json=human)
    assert response.status_code == 200
    assert response.json()["accepted"] is True
    assert response.json()["sponsor_amount"] == 0.25

    bot = {**human, "session_id": "unit-bot", "dwell_ms": 250, "actions_last_24h": 40,
           "seconds_since_last_action": 0.2, "is_webdriver": 1}
    response = client.post("/api/actions", json=bot)
    assert response.status_code == 200
    assert response.json()["accepted"] is False
    assert response.json()["reason"] in {"abuse_filter", "daily_limit"}


def test_daily_session_cap(client):
    event = {
        "campaign_id": "demo-mochi", "session_id": "cap-session", "action_type": "share",
        "dwell_ms": 9000, "actions_last_24h": 0, "seconds_since_last_action": 900,
        "copy_succeeded": 1, "new_visitor": 0, "is_webdriver": 0,
    }
    accepted = 0
    for i in range(6):
        response = client.post("/api/actions", json={**event, "actions_last_24h": i})
        if response.json()["accepted"]:
            accepted += 1
    assert accepted == 5
    assert response.json()["reason"] == "daily_limit"


def test_reset_restores_seed(client):
    client.post("/api/donations", json={"campaign_id": "demo-mochi", "amount_usd": 100, "donor_name": "QA", "message": ""})
    reset = client.post("/api/reset")
    assert reset.status_code == 200
    assert len(reset.json()["campaigns"]) == 6
    assert reset.json()["impact"]["donations_count"] == 11
    assert reset.json()["impact"]["donations_total"] == 490.0


def test_static_and_owner_assets(client):
    root = client.get("/")
    assert root.status_code == 200
    assert "Rescue Relay" in root.text
    assert client.get("/static/styles.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200
    card = client.get("/api/model-card").json()
    assert card["adoption"]["roc_auc"] > 0.65
    assert "caveat" in card["ask_optimizer"]
