"""
VedaPath Backend — Pydantic Request / Response Schemas
"""

from typing import Any, Literal
from pydantic import BaseModel, Field


# ─── Shared ───────────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str = "ok"
    app: str
    env: str


# ─── Dharma AI Chat ───────────────────────────────────────────────────────────

class ChatMessageIn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    history: list[ChatMessageIn] = Field(default_factory=list, max_length=20)
    scripture_filter: str | None = None          # "Gita" | "Vedas" | "Upanishads" | None


class ChatResponse(BaseModel):
    answer: str
    videos: list[dict[str, Any]] = []


# ─── Whisper Transcription ────────────────────────────────────────────────────

class TranscribeResponse(BaseModel):
    text: str


# ─── Image Identification ─────────────────────────────────────────────────────

class IdentifyRequest(BaseModel):
    image_base64: str = Field(..., description="Base-64 encoded JPEG / PNG")


class IdentifyResponse(BaseModel):
    name: str
    description: str
    mantra: str
    significance: str
    puja_instructions: str


# ─── Daily Shloka ─────────────────────────────────────────────────────────────

class ShlokaResponse(BaseModel):
    sanskrit: str
    transliteration: str
    meaning: str
    source: str
    application: str


# ─── Panchang ─────────────────────────────────────────────────────────────────

class MuhurtaItem(BaseModel):
    label: str
    time: str
    type: Literal["auspicious", "avoid"]


class FestivalItem(BaseModel):
    name: str
    date: str
    significance: str


class PanchangResponse(BaseModel):
    tithi: str
    nakshatra: str
    yoga: str
    vaar: str
    maasa: str
    karana: str
    rahu_kaal: str
    abhijit: str
    brahma_muhurta: str
    date_label: str
    muhurtas: list[MuhurtaItem]
    upcoming_festivals: list[FestivalItem]


# ─── YouTube Videos ───────────────────────────────────────────────────────────

class VideoItem(BaseModel):
    id: str
    title: str
    channel_title: str
    thumbnail: str
    url: str


class VideoSearchResponse(BaseModel):
    videos: list[VideoItem]
    query: str
