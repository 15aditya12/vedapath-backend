"""
VedaPath Backend — Videos Router
Proxies YouTube Data API searches so the API key stays server-side.
"""

import logging

from fastapi import APIRouter, Query

from models.schemas import VideoSearchResponse
from services.youtube_service import search_videos

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/videos", tags=["Videos"])


@router.get("/search", response_model=VideoSearchResponse)
async def search(
    q: str = Query(..., min_length=1, max_length=200, description="Search query"),
    max_results: int = Query(10, ge=1, le=25),
) -> VideoSearchResponse:
    """Search YouTube for spiritual / dharmic videos."""
    videos = await search_videos(q, max_results=max_results)
    return VideoSearchResponse(videos=videos, query=q)
