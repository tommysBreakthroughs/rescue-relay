"""Rescue Relay web app (FastAPI + static single-page UI)."""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import services, store
from .config import APP_NAME, APP_VERSION
from .schemas import ActionIn, CampaignCreate, DonationIn, PetProfile

HERE = Path(__file__).resolve().parent
STATIC = HERE / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    store.init_db()
    services.seed_demo()
    yield


app = FastAPI(title=APP_NAME, version=APP_VERSION, lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "app": APP_NAME,
        "version": APP_VERSION,
        "payment_mode": "simulated",
        "external_api_calls": False,
    }


@app.get("/api/pets")
def pets() -> dict:
    return {"campaigns": services.list_campaigns()}


@app.get("/api/pets/{campaign_id}")
def pet(campaign_id: str) -> dict:
    campaign = services.get_campaign(campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return {"campaign": campaign}


@app.post("/api/score")
def score(profile: PetProfile) -> dict:
    return {"score": services.score_pet(profile.model_dump()), "model": "adoption-appeal-v1"}


@app.post("/api/campaigns", status_code=201)
def create_campaign(payload: CampaignCreate) -> dict:
    try:
        campaign = services.create_campaign(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"campaign": campaign, "payment_mode": "simulated"}


@app.get("/api/campaigns/{campaign_id}/asks")
def asks(campaign_id: str, request: Request) -> dict:
    campaign = services.get_campaign(campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    try:
        return services.asks_for_campaign(campaign, dict(request.query_params))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/donations")
def donate(payload: DonationIn) -> dict:
    try:
        campaign = services.donate(payload.campaign_id, payload.amount_usd, payload.donor_name, payload.message)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Campaign not found") from exc
    return {"ok": True, "simulated": True, "campaign": campaign}


@app.post("/api/actions")
def action(payload: ActionIn) -> dict:
    try:
        result = services.record_action(payload.campaign_id, payload.model_dump())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Campaign not found") from exc
    return result


@app.get("/api/impact")
def impact() -> dict:
    return services.impact()


@app.get("/api/form-options")
def form_options() -> dict:
    return services.form_options()


@app.get("/api/model-card")
def model_card() -> dict:
    return services.get_registry().model_card()


@app.post("/api/reset")
def reset() -> dict:
    services.reset_demo()
    return {"ok": True, "campaigns": services.list_campaigns(), "impact": services.impact()}
