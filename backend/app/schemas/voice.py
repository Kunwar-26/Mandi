from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class TranscriptTurn(BaseModel):
    speaker: Literal["mandi", "supplier"]
    text: str


class VoiceCallCreate(BaseModel):
    vendor_name: str
    to_number: str | None = None
    channel: Literal["simulator", "twilio"] = "simulator"
    item: str
    qty: float = Field(default=1.0, gt=0)
    unit: str = "kg"
    target_price: float | None = None
    walk_away_price: float | None = None
    language: str = "Hinglish"
    status: Literal["initiated", "in_progress", "completed", "failed"] = "completed"
    twilio_call_sid: str | None = None
    quoted_unit_price: float | None = None
    delivery_eta: str | None = None
    summary: str | None = None
    transcript: list[TranscriptTurn] = Field(default_factory=list)


class VoiceCallRead(VoiceCallCreate):
    id: str
    outlet_id: str
    created_at: datetime | None = None
