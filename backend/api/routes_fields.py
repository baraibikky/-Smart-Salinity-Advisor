"""
backend/api/routes_fields.py
------------------------------
/api/fields, /api/farmers  — Field and farmer endpoints
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

router = APIRouter()


@router.get("/fields")
def list_fields(district: str | None = Query(None)):
    """List all demo fields, optionally filtered by district."""
    from data.demo_sensor_data import DEMO_FIELDS
    from data.district_geodata import get_field_geodata

    fields = DEMO_FIELDS
    if district:
        fields = [f for f in fields if f["district"].lower() == district.lower()]

    result = []
    for f in fields:
        geo = get_field_geodata(f["_id"])
        result.append({
            "_id": f["_id"],
            "name": f["name"],
            "district": f["district"],
            "block": f["block"],
            "lat": f["lat"],
            "lon": f["lon"],
            "area_ha": f["area_ha"],
            "farmer_id": f["farmer_id"],
            "soil_type": f["soil_type"],
            "is_coastal": f.get("is_coastal", False),
            "base_ec_demo": f["base_ec"],
            "scenario": f["scenario"],
            "geojson_polygon": geo,
            "is_simulated": True,
        })
    return result


@router.get("/fields/{field_id}")
def get_field(field_id: str):
    """Get a single field by ID."""
    from data.demo_sensor_data import get_field_definition
    from data.district_geodata import get_field_geodata

    field_def = get_field_definition(field_id)
    if field_def is None:
        raise HTTPException(status_code=404, detail=f"Field '{field_id}' not found")

    geo = get_field_geodata(field_id)
    return {
        **{k: v for k, v in field_def.items() if k not in ("trend_direction", "intrusion_events")},
        "geojson_polygon": geo,
        "is_simulated": True,
    }


@router.get("/farmers/{farmer_id}")
def get_farmer(farmer_id: str):
    """Return a demo farmer profile by ID."""
    from data.demo_sensor_data import DEMO_FARMERS

    for farmer in DEMO_FARMERS:
        if farmer["_id"] == farmer_id:
            return farmer
    raise HTTPException(status_code=404, detail=f"Farmer '{farmer_id}' not found")


@router.get("/farmers")
def list_farmers(district: str | None = Query(None)):
    """List all demo farmers, optionally filtered by district."""
    from data.demo_sensor_data import DEMO_FARMERS

    farmers = DEMO_FARMERS
    if district:
        farmers = [f for f in farmers if f["district"].lower() == district.lower()]
    return farmers
