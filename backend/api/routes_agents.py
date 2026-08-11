"""
backend/api/routes_agents.py
------------------------------
/api/agents  — Agent pipeline trigger endpoints
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

router = APIRouter()


class AgentRunRequest(BaseModel):
    field_id: str
    trigger: str = "manual"


@router.post("/agents/run")
def run_agents(request: AgentRunRequest):
    """
    Trigger the full 5-agent pipeline for a single field.
    Returns the complete dashboard entry for that field.
    """
    from data.demo_sensor_data import get_field_definition
    from orchestrator import run_pipeline

    if get_field_definition(request.field_id) is None:
        raise HTTPException(
            status_code=404,
            detail=f"Field '{request.field_id}' not found",
        )

    started_at = datetime.now(tz=timezone.utc)
    state = run_pipeline(request.field_id, trigger=request.trigger)
    completed_at = datetime.now(tz=timezone.utc)

    return {
        "field_id": request.field_id,
        "trigger": request.trigger,
        "started_at": started_at.isoformat(),
        "completed_at": completed_at.isoformat(),
        "duration_seconds": state.get("duration_seconds", 0),
        "dashboard_entry": state.get("dashboard_entry", {}),
        "salinity_report": state.get("salinity_report", {}),
        "crop_recommendation": state.get("crop_recommendation", {}),
        "irrigation_plan": state.get("irrigation_plan", {}),
        "alert_record": state.get("alert_record", {}),
    }


@router.post("/agents/run-all")
def run_all_agents():
    """
    Trigger the agent pipeline for all 9 demo fields.
    Returns a summary of all pipeline runs.
    """
    from data.demo_sensor_data import DEMO_FIELDS
    from orchestrator import run_pipeline

    results = []
    for field_def in DEMO_FIELDS:
        state = run_pipeline(field_def["_id"], trigger="manual_all")
        entry = state.get("dashboard_entry", {})
        results.append({
            "field_id": field_def["_id"],
            "field_name": field_def["name"],
            "district": field_def["district"],
            "health_score": entry.get("health_score"),
            "salinity_class": entry.get("salinity_class"),
            "alert_level": entry.get("alert_level"),
            "duration_seconds": state.get("duration_seconds"),
        })

    return {"fields_processed": len(results), "results": results}


@router.get("/agents/status")
def get_agent_status(field_id: str | None = Query(None)):
    """
    Return the run-status of all 5 agents.
    If field_id is supplied, returns status for that field only.
    Otherwise returns status for all 9 demo fields.
    """
    from orchestrator import get_agent_statuses
    from data.demo_sensor_data import DEMO_FIELDS

    if field_id:
        return {"field_id": field_id, "agent_statuses": get_agent_statuses(field_id)}

    all_statuses = {}
    for field_def in DEMO_FIELDS:
        all_statuses[field_def["_id"]] = get_agent_statuses(field_def["_id"])
    return {"all_field_statuses": all_statuses}


@router.post("/agents/cache/invalidate")
def invalidate_pipeline_cache(field_id: str | None = Query(None)):
    """
    Invalidate the in-memory result cache for one field or all fields.
    Useful for forcing a fresh pipeline run on the next dashboard request.
    """
    from orchestrator import invalidate_cache

    invalidate_cache(field_id)
    msg = f"Cache invalidated for field '{field_id}'." if field_id else "All caches invalidated."
    return {"message": msg}
