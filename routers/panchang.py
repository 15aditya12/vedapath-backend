"""
VedaPath Backend — Panchang Router
"""

import logging

from fastapi import APIRouter

from models.schemas import PanchangResponse
from services.panchang_service import get_panchang

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/panchang", tags=["Panchang"])


@router.get("", response_model=PanchangResponse)
async def panchang() -> PanchangResponse:
    """Return today's Hindu calendar data — tithi, nakshatra, yoga, muhurtas, and upcoming festivals."""
    return get_panchang()
