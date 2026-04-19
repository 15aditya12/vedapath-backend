"""
VedaPath — Payments Router
Razorpay payment link creation + webhook handler
"""

from __future__ import annotations

import hashlib
import hmac
import logging

import httpx
import razorpay
from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request
from pydantic import BaseModel

from config import get_settings

logger = logging.getLogger("vedapath.payments")
router = APIRouter(prefix="/payments", tags=["Payments"])


def _razorpay_client():
    s = get_settings()
    return razorpay.Client(auth=(s.razorpay_key_id, s.razorpay_key_secret))


# ─── Schemas ──────────────────────────────────────────────────────────────────

class CreateLinkRequest(BaseModel):
    user_id: str
    email: str
    name: str
    plan: str  # "monthly" | "yearly"


# ─── Create Payment Link ───────────────────────────────────────────────────────

@router.post("/create-link")
async def create_payment_link(body: CreateLinkRequest):
    s = get_settings()
    if not s.razorpay_key_id:
        raise HTTPException(status_code=500, detail="Razorpay not configured")

    amount = 19900 if body.plan == "monthly" else 99900  # paise

    client = _razorpay_client()
    try:
        link = client.payment_link.create({
            "amount": amount,
            "currency": "INR",
            "accept_partial": False,
            "description": f"VedaPath Pro — {'₹199/month' if body.plan == 'monthly' else '₹999/year'}",
            "customer": {
                "name": body.name,
                "email": body.email,
            },
            "notify": {"sms": False, "email": False},
            "reminder_enable": False,
            "notes": {
                "user_id": body.user_id,
                "plan": body.plan,
            },
            "callback_url": "vedapath://payment-success",
            "callback_method": "get",
        })
        return {"url": link["short_url"], "id": link["id"]}
    except Exception as e:
        logger.exception("Razorpay link creation failed")
        raise HTTPException(status_code=500, detail=str(e))


# ─── Webhook ──────────────────────────────────────────────────────────────────

async def _mark_subscribed(user_id: str, plan: str):
    s = get_settings()
    interval = "1 month" if plan == "monthly" else "1 year"

    async with httpx.AsyncClient() as client:
        resp = await client.patch(
            f"{s.supabase_url}/rest/v1/subscriptions",
            headers={
                "apikey": s.supabase_service_key,
                "Authorization": f"Bearer {s.supabase_service_key}",
                "Content-Type": "application/json",
                "Prefer": "return=minimal",
            },
            params={"user_id": f"eq.{user_id}"},
            json={
                "is_subscribed": True,
                "plan": "pro",
                "subscription_start": "now()",
                "subscription_end": f"now() + interval '{interval}'",
                "updated_at": "now()",
            },
        )
        if resp.status_code not in (200, 204):
            logger.error("Supabase update failed: %s %s", resp.status_code, resp.text)
        else:
            logger.info("User %s marked as subscribed (%s)", user_id, plan)


@router.post("/webhook")
async def razorpay_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_razorpay_signature: str = Header(None),
):
    s = get_settings()
    body = await request.body()

    # Verify signature
    expected = hmac.new(
        s.razorpay_key_secret.encode(),
        body,
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(expected, x_razorpay_signature or ""):
        raise HTTPException(status_code=400, detail="Invalid signature")

    payload = await request.json()
    event = payload.get("event", "")
    logger.info("Razorpay webhook: %s", event)

    if event == "payment_link.paid":
        entity = payload.get("payload", {}).get("payment_link", {}).get("entity", {})
        notes = entity.get("notes", {})
        user_id = notes.get("user_id")
        plan = notes.get("plan", "monthly")
        if user_id:
            background_tasks.add_task(_mark_subscribed, user_id, plan)

    return {"status": "ok"}
