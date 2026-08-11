"""
backend/main.py
----------------
FastAPI application entry point.

Startup sequence:
  1. Load settings from environment / .env
  2. Initialise Cloudant client (or in-memory fallback)
  3. Seed demo data if DEMO_MODE=true
  4. Register API routers
  5. Start background agent refresh scheduler

Run locally:
    cd backend
    uvicorn main:app --reload --port 8000
"""

from __future__ import annotations

import logging
import sys
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# ── ensure backend/ is on the path when run directly ─────────────────────────
sys.path.insert(0, os.path.dirname(__file__))

from config import settings

# Configure logging early
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


# ── Application lifespan (replaces deprecated on_event) ──────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup: initialise DB, seed demo data, start background scheduler.
    Shutdown: gracefully stop scheduler.
    """
    logger.info("=== %s v%s starting ===", settings.APP_NAME, settings.APP_VERSION)
    logger.info("DEMO_MODE=%s | IBM_CONFIGURED=%s | CLOUDANT_CONFIGURED=%s",
                settings.DEMO_MODE, settings.is_ibm_configured, settings.is_cloudant_configured)

    # Initialise Cloudant client (creates DBs if absent)
    from db.cloudant_client import get_cloudant_client
    db = get_cloudant_client()

    # Seed demo data if running in demo mode
    if settings.DEMO_MODE:
        logger.info("Seeding demo data (DEMO_MODE=true)...")
        from data.demo_sensor_data import seed_all_demo_data
        seed_all_demo_data(db, days=90)

    # Start background agent refresh scheduler
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    scheduler = AsyncIOScheduler(timezone="UTC")

    # Refresh all fields every 15 minutes in demo mode
    if settings.DEMO_MODE:
        from orchestrator import refresh_all_fields
        interval_minutes = 60 // settings.AGENT_REFRESH_RATE_PER_HOUR
        scheduler.add_job(
            refresh_all_fields,
            trigger="interval",
            minutes=interval_minutes,
            id="agent_refresh",
            name="Agent pipeline refresh (all fields)",
            max_instances=1,
            coalesce=True,
        )
        logger.info(
            "Background agent refresh scheduled every %d minutes.", interval_minutes
        )

    scheduler.start()
    app.state.scheduler = scheduler
    app.state.started_at = datetime.now(tz=timezone.utc)

    yield  # ── application runs here ──────────────────────────────────────────

    logger.info("=== Shutting down ===")
    scheduler.shutdown(wait=False)


# ── FastAPI application ───────────────────────────────────────────────────────

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Smart Salinity Ingress & Coastal Farmland Protection Advisor — "
        "Gujarat Hackathon 2026. "
        "Five AI agents powered by IBM Granite LLM monitor soil salinity, "
        "recommend crops, plan irrigation/reclamation, send farmer alerts, "
        "and serve a coastal farmland health dashboard."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API routers ───────────────────────────────────────────────────────────────
# Routers are registered here; their implementation is in api/routes_*.py
# (to be implemented in Phase 2).  We register them now so /docs shows
# planned endpoints even before the route implementations exist.

from api.routes_fields import router as fields_router
from api.routes_agents import router as agents_router
from api.routes_alerts import router as alerts_router
from api.routes_sensors import router as sensors_router
from api.routes_dashboard import router as dashboard_router

app.include_router(fields_router, prefix="/api", tags=["Fields"])
app.include_router(agents_router, prefix="/api", tags=["Agents"])
app.include_router(alerts_router, prefix="/api", tags=["Alerts"])
app.include_router(sensors_router, prefix="/api", tags=["Sensor Readings"])
app.include_router(dashboard_router, prefix="/api", tags=["Dashboard"])

# ── Health endpoint ───────────────────────────────────────────────────────────

@app.get("/api/health", tags=["Health"])
def health() -> dict:
    """
    System health check.
    Returns configuration status so the frontend can display a status badge.
    """
    from db.cloudant_client import get_cloudant_client
    db = get_cloudant_client()
    return {
        "status": "ok",
        "version": settings.APP_VERSION,
        "demo_mode": settings.DEMO_MODE,
        "ibm_configured": settings.is_ibm_configured,
        "cloudant_configured": settings.is_cloudant_configured,
        "cloudant_available": db.is_available(),
        "started_at": getattr(app.state, "started_at", None),
    }


# ── Root redirect ─────────────────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
def root():
    return JSONResponse(
        {"message": f"{settings.APP_NAME} API", "docs": "/docs"}
    )


# ── Global exception handler ──────────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error("Unhandled exception: %s", exc, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if settings.DEBUG else "An unexpected error occurred.",
        },
    )
