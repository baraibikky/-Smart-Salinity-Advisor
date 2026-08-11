"""
backend/api/routes_dashboard.py
---------------------------------
/api/dashboard, /api/geodata, /api/crops, /api/crops/recommend
"""

from __future__ import annotations

from fastapi import APIRouter, Query

router = APIRouter()


@router.get("/dashboard")
def get_dashboard(
    district: str | None = Query(None),
    refresh: bool = Query(False, description="Force re-run of all agent pipelines"),
):
    """
    Return the aggregated dashboard payload for all fields (or one district).

    On first call (cache cold) or when refresh=true, the agent pipeline runs for
    every requested field — this takes a few seconds but only happens once per
    cache TTL window (default 15 min).  Subsequent calls within TTL are instant.
    """
    from data.demo_sensor_data import DEMO_FIELDS
    from orchestrator import run_pipeline, get_agent_statuses

    fields_to_show = DEMO_FIELDS
    if district:
        fields_to_show = [f for f in DEMO_FIELDS if f["district"].lower() == district.lower()]

    district_stats: dict[str, list] = {}
    all_entries = []

    for field_def in fields_to_show:
        # use_cache=True means: return cached result if available (saves LLM calls)
        # use_cache=False when ?refresh=true forces fresh runs
        state = run_pipeline(field_def["_id"], trigger="dashboard", use_cache=not refresh)
        entry = state.get("dashboard_entry", {})
        # Attach agent statuses if not already embedded (cache hit may omit them)
        if "agent_statuses" not in entry:
            entry["agent_statuses"] = get_agent_statuses(field_def["_id"])
        all_entries.append(entry)

        d = field_def["district"]
        district_stats.setdefault(d, []).append(entry)

    # ── District summaries ─────────────────────────────────────────────────
    summaries = []
    for dist, entries in district_stats.items():
        valid_scores = [e.get("health_score", 50) for e in entries if e and "error" not in e]
        valid_ec = [e.get("ec_value", 0.0) for e in entries if e and "error" not in e]
        avg_health = round(sum(valid_scores) / len(valid_scores)) if valid_scores else 50
        avg_ec = round(sum(valid_ec) / len(valid_ec), 1) if valid_ec else 0.0
        criticals = sum(1 for e in entries if e.get("alert_level") == "CRITICAL")
        warnings = sum(1 for e in entries if e.get("alert_level") == "WARNING")

        class_order = ["Very High", "High", "Moderate", "Mild", "Negligible"]
        worst_class = "Negligible"
        for cls in class_order:
            if any(e.get("salinity_class") == cls for e in entries):
                worst_class = cls
                break

        summaries.append({
            "district": dist,
            "field_count": len(entries),
            "avg_ec": avg_ec,
            "health_score": avg_health,
            "salinity_class": worst_class,
            "critical_alerts": criticals,
            "warning_alerts": warnings,
        })

    from datetime import datetime as _dt, timezone as _tz
    return {
        "generated_at": _dt.now(tz=_tz.utc).isoformat(),
        "is_demo_data": True,
        "district_summaries": sorted(summaries, key=lambda s: s["district"]),
        "fields": all_entries,
    }


@router.get("/geodata/{district}")
def get_geodata(district: str):
    """Return GeoJSON FeatureCollection for a district's fields."""
    import json
    import os

    geo_path = os.path.join(
        os.path.dirname(__file__), "..", "data", "district_geodata.json"
    )
    with open(geo_path, encoding="utf-8") as f:
        geo_data = json.load(f)

    features = [
        feat for feat in geo_data["fields"]["features"]
        if feat["properties"].get("district", "").lower() == district.lower()
    ]

    return {"type": "FeatureCollection", "features": features}


@router.get("/crops")
def list_crops(
    ec_min: float | None = Query(None),
    ec_max: float | None = Query(None),
    season: str | None = Query(None),
    district: str | None = Query(None),
):
    """Browse the crop knowledge base with optional filters."""
    import json
    import os

    data_path = os.path.join(
        os.path.dirname(__file__), "..", "data", "crop_knowledge_base.json"
    )
    with open(data_path, encoding="utf-8") as f:
        crops = json.load(f)["crops"]

    if ec_min is not None:
        crops = [c for c in crops if c["ec_tolerance_max"] >= ec_min]
    if ec_max is not None:
        crops = [c for c in crops if c["ec_tolerance_min"] <= ec_max]
    if season:
        crops = [c for c in crops if season.capitalize() in c["seasons"]]
    if district:
        crops = [c for c in crops if district in c["district_suitability"]]

    return {"count": len(crops), "crops": crops}


@router.get("/crops/recommend/{field_id}")
def recommend_crops_for_field(field_id: str):
    """
    Run the full pipeline for a field and return its crop recommendation.
    Serves from cache when available.
    """
    from data.demo_sensor_data import get_field_definition
    from orchestrator import run_pipeline

    if get_field_definition(field_id) is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Field '{field_id}' not found")

    state = run_pipeline(field_id, trigger="crop_recommend", use_cache=True)

    # When served from cache, the data is nested inside dashboard_entry
    crop_rec = state.get("crop_recommendation") or (
        state.get("dashboard_entry", {}).get("crop_recommendation", {})
    )
    salinity = state.get("salinity_report") or (
        state.get("dashboard_entry", {}).get("salinity_report", {})
    )
    return {
        "field_id": field_id,
        "crop_recommendation": crop_rec,
        "salinity_report": salinity,
    }


@router.get("/irrigation/{field_id}")
def get_irrigation_plan(field_id: str):
    """
    Return the irrigation method and reclamation plan for a field.
    Serves from cache when available.
    """
    from data.demo_sensor_data import get_field_definition
    from orchestrator import run_pipeline

    if get_field_definition(field_id) is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Field '{field_id}' not found")

    state = run_pipeline(field_id, trigger="irrigation_plan", use_cache=True)

    irr_plan = state.get("irrigation_plan") or (
        state.get("dashboard_entry", {}).get("irrigation_plan", {})
    )
    salinity = state.get("salinity_report") or (
        state.get("dashboard_entry", {}).get("salinity_report", {})
    )
    return {
        "field_id": field_id,
        "irrigation_plan": irr_plan,
        "salinity_report": salinity,
    }
