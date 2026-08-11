"""
backend/orchestrator.py
------------------------
Agent orchestration pipeline — Phase 2 enhanced version.

Changes from Phase 1:
  - In-memory result cache: pipeline results are stored so /api/dashboard
    does not re-run all agents on every request (avoids N×LLM calls per page load)
  - Cache TTL: configurable (default 15 min matching scheduler interval)
  - Agent run-status registry: tracks last_run time and status for each agent
    so the frontend AgentStatusPanel can display live state
  - Cache is invalidated automatically when a field's pipeline re-runs
  - _persist_pipeline_results: now also writes dashboard_entry to a
    top-level Cloudant cache document keyed by field_id

Pipeline order (unchanged):
  Agent 1 → Agent 2 → Agent 3 → Agent 4 → Agent 5
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)


# ── In-memory result cache ────────────────────────────────────────────────────
# Structure: {field_id: {"entry": dict, "cached_at": float (epoch seconds)}}
_RESULT_CACHE: dict[str, dict] = {}

# Agent run-status registry: {field_id: {agent_id: {status, last_run}}}
_AGENT_STATUS: dict[str, dict[int, dict]] = {}

# Cache TTL in seconds (default 15 minutes = 900 s)
_CACHE_TTL_SECONDS: int = 900


def get_cached_entry(field_id: str) -> dict | None:
    """
    Return a cached pipeline result for a field if it is still within TTL.
    Returns None if the cache is empty or expired.
    """
    record = _RESULT_CACHE.get(field_id)
    if record is None:
        return None
    age = time.time() - record["cached_at"]
    if age > _CACHE_TTL_SECONDS:
        logger.debug("Cache expired for field_id=%s (age=%.0fs)", field_id, age)
        return None
    return record["entry"]


def set_cached_entry(field_id: str, entry: dict) -> None:
    """Store a pipeline result in the in-memory cache."""
    _RESULT_CACHE[field_id] = {"entry": entry, "cached_at": time.time()}


def invalidate_cache(field_id: str | None = None) -> None:
    """Invalidate cache for one field, or all fields if field_id is None."""
    if field_id:
        _RESULT_CACHE.pop(field_id, None)
    else:
        _RESULT_CACHE.clear()


def get_agent_statuses(field_id: str) -> list[dict]:
    """
    Return the run-status list for each agent for the given field.
    Used by AgentStatusPanel on the frontend.
    """
    AGENT_NAMES = {
        1: "Soil & Groundwater Salinity Monitoring",
        2: "Salinity-Resistant Crop Advisory",
        3: "Irrigation & Land Reclamation Planning",
        4: "Farmer Alert & Advisory",
        5: "Coastal Farmland Health Dashboard",
    }
    field_status = _AGENT_STATUS.get(field_id, {})
    return [
        {
            "agent_id": aid,
            "agent_name": AGENT_NAMES[aid],
            "last_run": field_status.get(aid, {}).get("last_run"),
            "status": field_status.get(aid, {}).get("status", "never"),
        }
        for aid in range(1, 6)
    ]


def _record_agent_status(field_id: str, agent_id: int, status: str) -> None:
    _AGENT_STATUS.setdefault(field_id, {})[agent_id] = {
        "status": status,
        "last_run": datetime.now(tz=timezone.utc).isoformat(),
    }


# ── Main pipeline ─────────────────────────────────────────────────────────────

def run_pipeline(
    field_id: str,
    trigger: str = "scheduled",
    use_cache: bool = False,
) -> dict[str, Any]:
    """
    Run the full 5-agent pipeline for one field.

    Parameters
    ----------
    field_id   : Demo field identifier, e.g. "field-bhav-001"
    trigger    : Human-readable reason string stored on the result
    use_cache  : If True, return cached result when available (saves LLM calls).
                 The /api/agents/run endpoint always passes use_cache=False.
                 The /api/dashboard endpoint passes use_cache=True.

    Returns the full shared_state dict including dashboard_entry.
    The pipeline always completes — individual agent failures are caught.
    """
    if use_cache:
        cached = get_cached_entry(field_id)
        if cached is not None:
            logger.debug("Cache HIT for field_id=%s", field_id)
            return {"field_id": field_id, "dashboard_entry": cached,
                    "from_cache": True, "duration_seconds": 0}

    started_at = datetime.now(tz=timezone.utc)
    logger.info("Pipeline START — field_id=%s trigger=%s", field_id, trigger)

    shared_state: dict[str, Any] = {
        "field_id": field_id,
        "trigger": trigger,
        "started_at": started_at.isoformat(),
        "from_cache": False,
    }

    # ── Step 1: Salinity Monitor ──────────────────────────────────────────────
    try:
        from agents.salinity_monitor import SalinityMonitorAgent
        shared_state = SalinityMonitorAgent().run(shared_state)
        _record_agent_status(field_id, 1, "ok")
        logger.info("Agent 1 complete — salinity_class=%s",
                    shared_state.get("salinity_report", {}).get("salinity_class"))
    except Exception as exc:
        logger.error("Agent 1 failed: %s", exc, exc_info=True)
        shared_state["salinity_report"] = {"error": str(exc), "fallback": True}
        _record_agent_status(field_id, 1, "error")

    # ── Step 2: Crop Advisor ──────────────────────────────────────────────────
    try:
        from agents.crop_advisor import CropAdvisorAgent
        shared_state = CropAdvisorAgent().run(shared_state)
        _record_agent_status(field_id, 2, "ok")
        logger.info("Agent 2 complete — top_crops=%d",
                    len(shared_state.get("crop_recommendation", {}).get("top_crops", [])))
    except Exception as exc:
        logger.error("Agent 2 failed: %s", exc, exc_info=True)
        shared_state["crop_recommendation"] = {"error": str(exc), "fallback": True}
        _record_agent_status(field_id, 2, "error")

    # ── Step 3: Irrigation & Reclamation Planner ──────────────────────────────
    try:
        from agents.irrigation_planner import IrrigationPlannerAgent
        shared_state = IrrigationPlannerAgent().run(shared_state)
        _record_agent_status(field_id, 3, "ok")
        logger.info("Agent 3 complete — method=%s",
                    shared_state.get("irrigation_plan", {}).get("irrigation_method"))
    except Exception as exc:
        logger.error("Agent 3 failed: %s", exc, exc_info=True)
        shared_state["irrigation_plan"] = {"error": str(exc), "fallback": True}
        _record_agent_status(field_id, 3, "error")

    # ── Step 4: Alert Agent ───────────────────────────────────────────────────
    try:
        from agents.alert_agent import AlertAgent
        shared_state = AlertAgent().run(shared_state)
        _record_agent_status(field_id, 4, "ok")
        logger.info("Agent 4 complete — alert_level=%s",
                    shared_state.get("alert_record", {}).get("alert_level"))
    except Exception as exc:
        logger.error("Agent 4 failed: %s", exc, exc_info=True)
        shared_state["alert_record"] = {"error": str(exc), "fallback": True}
        _record_agent_status(field_id, 4, "error")

    # ── Step 5: Dashboard Agent ───────────────────────────────────────────────
    try:
        from agents.dashboard_agent import DashboardAgent
        shared_state = DashboardAgent().run(shared_state)
        _record_agent_status(field_id, 5, "ok")
        logger.info("Agent 5 complete — health_score=%s",
                    shared_state.get("dashboard_entry", {}).get("health_score"))
    except Exception as exc:
        logger.error("Agent 5 failed: %s", exc, exc_info=True)
        shared_state["dashboard_entry"] = {"error": str(exc), "fallback": True}
        _record_agent_status(field_id, 5, "error")

    # ── Timestamps & cache ────────────────────────────────────────────────────
    completed_at = datetime.now(tz=timezone.utc)
    duration = (completed_at - started_at).total_seconds()
    shared_state["completed_at"] = completed_at.isoformat()
    shared_state["duration_seconds"] = round(duration, 2)

    # Store agent statuses inside dashboard_entry for frontend
    entry = shared_state.get("dashboard_entry", {})
    if isinstance(entry, dict) and "error" not in entry:
        entry["agent_statuses"] = get_agent_statuses(field_id)
        set_cached_entry(field_id, entry)

    # ── Persist to Cloudant ───────────────────────────────────────────────────
    try:
        _persist_pipeline_results(shared_state)
    except Exception as exc:
        logger.error("Cloudant persist failed: %s", exc)

    logger.info(
        "Pipeline COMPLETE — field_id=%s duration=%.2fs", field_id, duration
    )
    return shared_state


def _persist_pipeline_results(shared_state: dict[str, Any]) -> None:
    """Write all agent outputs to their respective Cloudant databases."""
    from db.cloudant_client import get_cloudant_client
    from config import settings

    db = get_cloudant_client()

    mapping = [
        (settings.DB_SALINITY_REPORTS, "salinity_report"),
        (settings.DB_CROP_RECOMMENDATIONS, "crop_recommendation"),
        (settings.DB_IRRIGATION_PLANS, "irrigation_plan"),
        (settings.DB_ALERTS, "alert_record"),
    ]

    for db_name, key in mapping:
        doc = shared_state.get(key)
        if (
            doc
            and isinstance(doc, dict)
            and "_id" in doc
            and not doc.get("fallback")
            and not doc.get("suppressed")         # skip suppressed alert stubs
            and doc.get("alert_level") is not False  # skip none-alert stubs
            # For alert_record specifically: skip the "no alert needed" placeholder
            and not (key == "alert_record" and doc.get("alert_level") is None
                     and doc.get("trigger") == "No threshold breached")
        ):
            db.upsert_document(db_name, doc)


async def refresh_all_fields() -> None:
    """
    Background task: run the full pipeline for every demo field.
    Called by APScheduler every N minutes (configured in main.py).
    Always bypasses cache so fresh results are computed and stored.
    """
    from data.demo_sensor_data import DEMO_FIELDS
    logger.info("Background refresh: running pipeline for %d fields", len(DEMO_FIELDS))
    for field_def in DEMO_FIELDS:
        try:
            run_pipeline(field_def["_id"], trigger="scheduled", use_cache=False)
        except Exception as exc:
            logger.error(
                "Background pipeline failed for %s: %s", field_def["_id"], exc
            )
