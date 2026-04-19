"""
VedaPath — Python FastAPI Backend
Production-ready entry point with CORS, rate-limiting, structured logging,
and a health-check endpoint.

Run locally:
    uvicorn main:app --reload --port 8000

Or with the env file:
    uvicorn main:app --reload --port 8000 --env-file .env
"""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from config import get_settings
from models.schemas import HealthResponse
from routers import dharma, panchang, videos, payments

# ─── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("vedapath")


# ─── Rate Limiter ─────────────────────────────────────────────────────────────

limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"])


# ─── Lifespan ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logger.info("🕉️  VedaPath backend starting — env=%s", settings.app_env)
    if not settings.openai_api_key:
        logger.warning("⚠️  OPENAI_API_KEY is not set — AI features will fail")
    if not settings.youtube_api_key:
        logger.warning("⚠️  YOUTUBE_API_KEY is not set — video search will use fallbacks")
    yield
    logger.info("🙏  VedaPath backend shutting down")


# ─── App ──────────────────────────────────────────────────────────────────────

settings = get_settings()

app = FastAPI(
    title="VedaPath API",
    description="Production-ready backend for the VedaPath Sanatan Dharma app.",
    version="1.0.0",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    lifespan=lifespan,
)

# Rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Request Timing Middleware ─────────────────────────────────────────────────

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration = time.perf_counter() - start
    response.headers["X-Process-Time"] = f"{duration:.4f}s"
    return response


# ─── Global Exception Handler ─────────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal error occurred. Please try again."},
    )


# ─── Routers ──────────────────────────────────────────────────────────────────

API_PREFIX = "/api/v1"

app.include_router(dharma.router, prefix=API_PREFIX)
app.include_router(panchang.router, prefix=API_PREFIX)
app.include_router(videos.router, prefix=API_PREFIX)
app.include_router(payments.router, prefix=API_PREFIX)


# ─── Health Check ─────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health():
    """Lightweight health probe — used by load balancers and uptime monitors."""
    return HealthResponse(app=settings.app_name, env=settings.app_env)


@app.get("/", include_in_schema=False)
async def root():
    return {"message": "🕉️  VedaPath API — Jai Shri Hari", "docs": "/docs"}


# ─── Dev entry point ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.port,
        reload=settings.debug,
        log_level="info",
    )
