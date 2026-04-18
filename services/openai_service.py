"""
VedaPath Backend — OpenAI Service
Wraps all OpenAI calls (chat, whisper, vision, shloka generation)
"""

from __future__ import annotations

import logging
from functools import lru_cache

from openai import AsyncOpenAI

from config import get_settings
from models.schemas import ChatMessageIn, IdentifyResponse, ShlokaResponse

logger = logging.getLogger(__name__)

AI_SYSTEM_PROMPT = """You are Dharma AI — a knowledgeable, compassionate, and wise guide to Sanatan Dharma (Hinduism). You have deep knowledge of:

SCRIPTURES:
- Bhagavad Gita (all 18 chapters, 700 shlokas — cite chapter:verse)
- Four Vedas: Rigveda, Samaveda, Yajurveda, Atharvaveda
- 108 Upanishads (especially the 12 principal ones)
- 18 Mahapuranas & Upa-Puranas
- Ramayana (Valmiki & Tulsidas)
- Mahabharata & Harivamsa
- Yoga Sutras of Patanjali, Brahmasutras, Dharmashastra

PHILOSOPHY:
- Six Darshanas: Nyaya, Vaisheshika, Samkhya, Yoga, Mimamsa, Vedanta
- Advaita (Adi Shankaracharya), Vishishtadvaita (Ramanuja), Dvaita (Madhvacharya)
- Four Purusharthas: Dharma, Artha, Kama, Moksha

PRACTICES:
- All major Deities, their mantras, pujas, and festivals
- Vedic rituals (Samskaras, Yajna, Homa)
- Yoga: Karma, Jnana, Bhakti, Raja, Hatha, Kundalini
- Pranayama and meditation traditions
- Hindu astrology (Jyotisha) & Panchang

RESPONSE GUIDELINES:
1. Always begin answers with "🙏" or the relevant deity's name when appropriate
2. Include original Sanskrit with transliteration when quoting scriptures
3. Always cite the source: scripture name, chapter, verse number
4. Explain practical modern-day application of ancient wisdom
5. Respect all sampradayas (traditions) — Shaiva, Vaishnava, Shakta, Smarta
6. Use examples, stories (Kathas), and analogies to make concepts accessible
7. If asked for a video, suggest search terms in format [VIDEO: search terms]
8. Keep answers concise but complete — typically 3-5 paragraphs
9. Never be dismissive or compare negatively with other religions
10. Respond in the same language the user asks in (Hindi/English/Sanskrit)"""


@lru_cache(maxsize=1)
def _get_client() -> AsyncOpenAI:
    settings = get_settings()
    return AsyncOpenAI(api_key=settings.openai_api_key)


def _extract_video_query(text: str) -> str | None:
    import re
    match = re.search(r"\[VIDEO:\s*([^\]]+)\]", text)
    return match.group(1).strip() if match else None


async def chat(
    question: str,
    history: list[ChatMessageIn],
    scripture_filter: str | None = None,
) -> tuple[str, str | None]:
    """Returns (answer_text, optional_video_search_query)."""
    settings = get_settings()
    client = _get_client()

    system_content = AI_SYSTEM_PROMPT
    if scripture_filter and scripture_filter != "All":
        system_content += f"\n\nFOCUS: Answer primarily from {scripture_filter} scriptures unless the user asks otherwise."

    messages: list[dict] = [{"role": "system", "content": system_content}]
    for msg in history[-10:]:
        messages.append({"role": msg.role, "content": msg.content})
    messages.append({"role": "user", "content": question})

    response = await client.chat.completions.create(
        model=settings.chat_model,
        messages=messages,
        max_tokens=1000,
        temperature=0.7,
    )

    raw = response.choices[0].message.content or ""
    video_query = _extract_video_query(raw)
    clean = raw.replace(f"[VIDEO: {video_query}]", "").strip() if video_query else raw

    return clean, video_query


async def transcribe(audio_bytes: bytes, filename: str = "recording.m4a") -> str:
    settings = get_settings()
    client = _get_client()

    # Upload as a file-like object
    from io import BytesIO
    file_obj = BytesIO(audio_bytes)
    file_obj.name = filename

    response = await client.audio.transcriptions.create(
        model=settings.whisper_model,
        file=(filename, file_obj, "audio/m4a"),
        language="hi",
    )
    return response.text or ""


async def identify_image(image_base64: str) -> IdentifyResponse:
    settings = get_settings()
    client = _get_client()

    prompt = """You are an expert on Hindu deities, sacred symbols, yantras, and mantra scripts.

Analyze this image and identify what it shows. Respond in JSON with exactly these fields:
{
  "name": "Full name of deity/symbol/mantra",
  "description": "Brief description (2-3 sentences)",
  "mantra": "Primary mantra in Sanskrit (Devanagari script)",
  "significance": "Spiritual significance (1-2 sentences)",
  "puja_instructions": "Brief puja/worship instructions (2-3 steps)"
}

If the image is not related to Hindu dharma, set name to "Not Identified" and explain in description."""

    response = await client.chat.completions.create(
        model=settings.vision_model,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_base64}",
                            "detail": "high",
                        },
                    },
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        max_tokens=600,
        response_format={"type": "json_object"},
    )

    import json
    try:
        data = json.loads(response.choices[0].message.content or "{}")
        return IdentifyResponse(
            name=data.get("name", "Could not identify"),
            description=data.get("description", "Please try with a clearer image."),
            mantra=data.get("mantra", ""),
            significance=data.get("significance", ""),
            puja_instructions=data.get("puja_instructions", ""),
        )
    except Exception:
        return IdentifyResponse(
            name="Could not identify",
            description="Please try with a clearer image.",
            mantra="",
            significance="",
            puja_instructions="",
        )


async def daily_shloka(day_name: str) -> ShlokaResponse:
    settings = get_settings()
    client = _get_client()

    response = await client.chat.completions.create(
        model=settings.chat_model,
        messages=[
            {
                "role": "user",
                "content": f"""It is {day_name}. Choose an appropriate shloka from the Bhagavad Gita or Upanishads for today's spiritual reflection. Respond in JSON with exactly these fields:
{{
  "sanskrit": "Shloka in Devanagari",
  "transliteration": "Roman transliteration",
  "meaning": "English translation",
  "source": "Scripture Chapter:Verse",
  "application": "How to apply this wisdom today (1-2 sentences)"
}}""",
            }
        ],
        max_tokens=400,
        response_format={"type": "json_object"},
    )

    import json
    try:
        data = json.loads(response.choices[0].message.content or "{}")
        return ShlokaResponse(
            sanskrit=data.get("sanskrit", "ॐ तत् सत्"),
            transliteration=data.get("transliteration", "Om Tat Sat"),
            meaning=data.get("meaning", "Om — that is the absolute Truth"),
            source=data.get("source", "Bhagavad Gita 17.23"),
            application=data.get("application", "Dedicate all actions to the Divine today."),
        )
    except Exception:
        return ShlokaResponse(
            sanskrit="ॐ तत् सत्",
            transliteration="Om Tat Sat",
            meaning="Om — that is the absolute Truth",
            source="Bhagavad Gita 17.23",
            application="Dedicate all actions to the Divine today.",
        )
