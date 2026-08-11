"""
backend/api/routes_sensors.py
-------------------------------
/api/sensor-readings  — Raw sensor reading endpoints
"""

from __future__ import annotations

from fastapi import APIRouter, Query

router = APIRouter()


@router.get("/sensor-readings/{field_id}")
def get_sensor_readings(
    field_id: str,
    days: int = Query(7, ge=1, le=90, description="Number of days of history"),
):
    """
    Return simulated sensor readings for a field.
    In DEMO_MODE, readings are generated on-the-fly from demo_sensor_data.py.
    """
    from config import settings
    from data.demo_sensor_data import get_readings_for_field, get_field_definition

    if get_field_definition(field_id) is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Field '{field_id}' not found")

    readings = get_readings_for_field(field_id, days=days)
    return {
        "field_id": field_id,
        "days": days,
        "count": len(readings),
        "is_simulated": True,
        "readings": readings,
    }


@router.get("/salinity/{field_id}")
def get_salinity_reports(
    field_id: str,
    limit: int = Query(30, le=100),
):
    """Return stored salinity reports for a field from Cloudant."""
    from config import settings
    from db.cloudant_client import get_cloudant_client

    db = get_cloudant_client()
    reports = db.query_documents(
        settings.DB_SALINITY_REPORTS,
        selector={"field_id": field_id},
        limit=limit,
    )
    reports.sort(key=lambda r: r.get("timestamp", ""), reverse=True)
    return {"field_id": field_id, "count": len(reports), "reports": reports}
