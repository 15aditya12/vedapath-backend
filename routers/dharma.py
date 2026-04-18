"""
VedaPath Backend — Dharma Router
Endpoints: chat, transcribe, identify-image, daily-shloka
"""

from __future__ import annotations

import logging
from datetime import datetime

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from models.schemas import (
    ChatRequest,
    ChatResponse,
    IdentifyRequest,
    IdentifyResponse,
    ShlokaResponse,
    TranscribeResponse,
)
from services import openai_service
from services import youtube_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/dharma", tags=["Dharma AI"])


@router.post("/chat", response_model=ChatResponse)
async def chat(body: ChatRequest) -> ChatResponse:
    """
    Ask Dharma AI a question about Hindu scriptures, philosophy, or practices.
    """
    try:
        answer, video_query = await openai_service.chat(
            question=body.question,
            history=body.history,
            scripture_filter=body.scripture_filter,
        )
    except Exception as exc:
        logger.exception("OpenAI chat error")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Dharma AI is temporarily unavailable. Please try again.",
        ) from exc

    videos: list[dict] = []
    if video_query:
        try:
            raw_videos = await youtube_service.search_videos(video_query, max_results=3)
            videos = [v.model_dump() for v in raw_videos]
        except Exception:
            logger.warning("YouTube search failed for query: %s", video_query)

    return ChatResponse(answer=answer, videos=videos)


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe(audio: UploadFile = File(...)) -> TranscribeResponse:
    """
    Transcribe an audio recording (m4a / wav / mp3) via Whisper.
    Returns transcribed text (supports Hindi, Sanskrit, English).
    """
    content = await audio.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty audio file")

    try:
        text = await openai_service.transcribe(content, filename=audio.filename or "recording.m4a")
    except Exception as exc:
        logger.exception("Whisper transcription error")
        raise HTTPException(status_code=502, detail="Transcription failed") from exc

    return TranscribeResponse(text=text)


@router.post("/identify", response_model=IdentifyResponse)
async def identify(body: IdentifyRequest) -> IdentifyResponse:
    """
    Identify a Hindu deity, symbol, or yantra from a base-64 encoded image.
    """
    if not body.image_base64:
        raise HTTPException(status_code=400, detail="image_base64 is required")

    try:
        result = await openai_service.identify_image(body.image_base64)
    except Exception as exc:
        logger.exception("GPT-4o vision error")
        raise HTTPException(status_code=502, detail="Image identification failed") from exc

    return result


@router.get("/shloka/daily", response_model=ShlokaResponse)
async def daily_shloka() -> ShlokaResponse:
    """
    Return today's shloka from the Bhagavad Gita or Upanishads.
    (Response is cached per day via the service layer.)
    """
    day_name = datetime.now().strftime("%A")
    try:
        return await openai_service.daily_shloka(day_name)
    except Exception as exc:
        logger.exception("Daily shloka generation error")
        raise HTTPException(status_code=502, detail="Shloka generation failed") from exc
