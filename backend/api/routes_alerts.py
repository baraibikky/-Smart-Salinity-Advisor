"""
backend/api/routes_alerts.py
------------------------------
/api/alerts  — Alert management endpoints
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query

router = APIRouter()


@router.get("/alerts")
def list_alerts(
    level: str | None = Query(None, description="Filter by level: INFO, WARNING, CRITICAL"),
    field_id: str | None = Query(None),
    limit: int = Query(50, le=200),
):
    """List alerts from Cloudant (or in-memory store)."""
    from config import settings
    from db.cloudant_client import get_cloudant_client

    db = get_cloudant_client()
    selector: dict = {}
    if field_id:
        selector["field_id"] = field_id
    if level:
        selector["alert_level"] = level.upper()

    if selector:
        alerts = db.query_documents(settings.DB_ALERTS, selector=selector, limit=limit)
    else:
        alerts = db.get_all_documents(settings.DB_ALERTS, limit=limit)

    # Sort by timestamp descending
    alerts.sort(key=lambda a: a.get("timestamp", ""), reverse=True)
    return {"count": len(alerts), "alerts": alerts}


@router.post("/alerts/{alert_id}/ack")
def acknowledge_alert(alert_id: str):
    """Mark an alert as acknowledged."""
    from config import settings
    from db.cloudant_client import get_cloudant_client

    db = get_cloudant_client()
    alert = db.get_document(settings.DB_ALERTS, alert_id)

    if alert is None:
        raise HTTPException(status_code=404, detail=f"Alert '{alert_id}' not found")

    now = datetime.now(tz=timezone.utc).isoformat()
    alert["notified"] = True
    alert["ack_timestamp"] = now
    db.upsert_document(settings.DB_ALERTS, alert)

    return {
        "alert_id": alert_id,
        "ack_timestamp": now,
        "message": "Alert acknowledged.",
    }


@router.post("/alerts/{alert_id}/unack")
def unacknowledge_alert(alert_id: str):
    """Revert an alert back to unacknowledged (pending) state."""
    from config import settings
    from db.cloudant_client import get_cloudant_client

    db = get_cloudant_client()
    alert = db.get_document(settings.DB_ALERTS, alert_id)

    if alert is None:
        raise HTTPException(status_code=404, detail=f"Alert '{alert_id}' not found")

    alert["notified"] = False
    alert["ack_timestamp"] = None
    db.upsert_document(settings.DB_ALERTS, alert)

    return {
        "alert_id": alert_id,
        "ack_timestamp": None,
        "message": "Alert reopened.",
    }
