"""
VedaPath Backend — YouTube Service
Searches YouTube Data API v3 and returns structured video results.
"""

from __future__ import annotations

import logging
import urllib.parse

import httpx

from config import get_settings
from models.schemas import VideoItem

logger = logging.getLogger(__name__)

YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"

# Fallback results when API key is missing / quota exceeded
FALLBACK_VIDEOS: list[VideoItem] = [
    VideoItem(
        id="fallback-1",
        title="Bhagavad Gita Full Discourse — Swami Mukundananda",
        channel_title="JKYog",
        thumbnail="",
        url="https://www.youtube.com/watch?v=1aSB7TA6RL0",
    ),
    VideoItem(
        id="fallback-2",
        title="Shrimad Bhagavad Gita — Chapter 2 Sankhya Yoga",
        channel_title="ISKCON",
        thumbnail="",
        url="https://www.youtube.com/watch?v=WZKjuXm3EuY",
    ),
]


async def search_videos(query: str, max_results: int = 10) -> list[VideoItem]:
    settings = get_settings()
    if not settings.youtube_api_key:
        logger.warning("YOUTUBE_API_KEY not set — returning fallback videos")
        return FALLBACK_VIDEOS[:max_results]

    params = {
        "part": "snippet",
        "q": query,
        "type": "video",
        "maxResults": str(max_results),
        "key": settings.youtube_api_key,
        "videoCategoryId": "29",   # Nonprofits & Activism — closest to spiritual
        "relevanceLanguage": "en",
        "safeSearch": "strict",
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(YOUTUBE_SEARCH_URL, params=params)
            resp.raise_for_status()
            data = resp.json()

        videos: list[VideoItem] = []
        for item in data.get("items", []):
            video_id = item["id"].get("videoId", "")
            snippet = item.get("snippet", {})
            thumbnails = snippet.get("thumbnails", {})
            thumb = (
                thumbnails.get("high", {}).get("url")
                or thumbnails.get("medium", {}).get("url")
                or thumbnails.get("default", {}).get("url")
                or ""
            )
            videos.append(
                VideoItem(
                    id=video_id,
                    title=snippet.get("title", ""),
                    channel_title=snippet.get("channelTitle", ""),
                    thumbnail=thumb,
                    url=f"https://www.youtube.com/watch?v={video_id}",
                )
            )
        return videos
    except httpx.HTTPError as exc:
        logger.error("YouTube API error: %s", exc)
        return FALLBACK_VIDEOS[:max_results]
