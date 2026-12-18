"""Pydantic request schemas for Rescue Relay."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class PetProfile(BaseModel):
    name: str = Field(default="Unnamed pet", min_length=1, max_length=60)
    pet_type: Literal["dog", "cat"] = "dog"
    breed_id: int = Field(default=307, ge=0, le=500)
    age_months: int = Field(default=12, ge=0, le=360)
    gender: Literal["male", "female", "mixed"] = "mixed"
    health: Literal["healthy", "minor", "unhealthy"] = "healthy"
    vaccinated: Literal["yes", "no", "not_sure"] = "not_sure"
    dewormed: Literal["yes", "no", "not_sure"] = "not_sure"
    sterilized: Literal["yes", "no", "not_sure"] = "not_sure"
    fee: float = Field(default=0, ge=0, le=2000)
    photos: int = Field(default=1, ge=0, le=50)
    videos: int = Field(default=0, ge=0, le=10)
    state_id: int = 41326
    maturity_size: Literal["small", "medium", "large", "extra_large"] = "medium"
    fur_length: Literal["short", "medium", "long"] = "short"
    quantity: int = Field(default=1, ge=1, le=30)
    description: str = Field(default="", max_length=2000)


class CampaignCreate(PetProfile):
    goal_usd: float = Field(default=300, ge=25, le=10000)
    purpose: str = Field(default="urgent care", max_length=120)
    organization: str = Field(default="Local rescue partner", max_length=120)


class DonationIn(BaseModel):
    campaign_id: str
    amount_usd: float = Field(ge=1, le=5000)
    donor_name: str = Field(default="Anonymous friend", max_length=60)
    message: str = Field(default="", max_length=240)


class ActionIn(BaseModel):
    campaign_id: str
    session_id: str = Field(default="anonymous", max_length=80)
    action_type: Literal["share", "boost"] = "share"
    dwell_ms: float = Field(default=1000, ge=0, le=3_600_000)
    actions_last_24h: float = Field(default=0, ge=0, le=1_000_000)
    seconds_since_last_action: float = Field(default=3600, ge=0, le=10_000_000)
    copy_succeeded: int = Field(default=0, ge=0, le=1)
    new_visitor: int = Field(default=1, ge=0, le=1)
    is_webdriver: int = Field(default=0, ge=0, le=1)
