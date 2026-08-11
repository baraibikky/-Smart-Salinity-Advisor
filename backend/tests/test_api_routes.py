"""
backend/tests/test_api_routes.py
----------------------------------
Integration tests for the FastAPI API routes.
Uses TestClient; no real IBM Cloud services required (DEMO_MODE=true).
"""

import os
import pytest

# Force demo mode and disable IBM Cloud for tests
os.environ.setdefault("DEMO_MODE", "true")
os.environ.setdefault("IBM_API_KEY", "")
os.environ.setdefault("WATSONX_PROJECT_ID", "")
os.environ.setdefault("CLOUDANT_URL", "")
os.environ.setdefault("CLOUDANT_APIKEY", "")


@pytest.fixture(scope="module")
def client():
    """Create a TestClient with the FastAPI app."""
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

    from main import app
    from fastapi.testclient import TestClient

    # Use TestClient without triggering the full lifespan for speed
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


# ── /api/health ───────────────────────────────────────────────────────────────

def test_health_ok(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "version" in data
    assert "demo_mode" in data


# ── /api/fields ───────────────────────────────────────────────────────────────

def test_list_all_fields(client):
    resp = client.get("/api/fields")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 9          # 9 demo fields


def test_list_fields_by_district(client):
    resp = client.get("/api/fields?district=Bhavnagar")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 3          # 3 Bhavnagar fields
    for f in data:
        assert f["district"] == "Bhavnagar"


def test_get_field_by_id(client):
    resp = client.get("/api/fields/field-bhav-001")
    assert resp.status_code == 200
    data = resp.json()
    assert data["_id"] == "field-bhav-001"
    assert data["district"] == "Bhavnagar"


def test_get_field_not_found(client):
    resp = client.get("/api/fields/field-nonexistent")
    assert resp.status_code == 404


# ── /api/sensor-readings ─────────────────────────────────────────────────────

def test_get_sensor_readings(client):
    resp = client.get("/api/sensor-readings/field-bhav-001?days=7")
    assert resp.status_code == 200
    data = resp.json()
    assert data["field_id"] == "field-bhav-001"
    assert data["is_simulated"] is True
    assert len(data["readings"]) > 0
    # Verify all readings are flagged as simulated
    for r in data["readings"]:
        assert r["is_simulated"] is True


def test_sensor_readings_field_not_found(client):
    resp = client.get("/api/sensor-readings/field-fake-999")
    assert resp.status_code == 404


# ── /api/crops ────────────────────────────────────────────────────────────────

def test_list_all_crops(client):
    resp = client.get("/api/crops")
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == 15


def test_filter_crops_by_ec(client):
    resp = client.get("/api/crops?ec_min=6&ec_max=10")
    assert resp.status_code == 200
    data = resp.json()
    # All returned crops should overlap with EC range 6–10
    for crop in data["crops"]:
        assert crop["ec_tolerance_max"] >= 6
        assert crop["ec_tolerance_min"] <= 10


def test_filter_crops_by_season(client):
    resp = client.get("/api/crops?season=Rabi")
    assert resp.status_code == 200
    data = resp.json()
    for crop in data["crops"]:
        assert "Rabi" in crop["seasons"]


# ── /api/alerts ───────────────────────────────────────────────────────────────

def test_list_alerts_empty(client):
    """Alerts list returns 200 even when empty."""
    resp = client.get("/api/alerts")
    assert resp.status_code == 200
    data = resp.json()
    assert "alerts" in data
    assert "count" in data


# ── /api/farmers ──────────────────────────────────────────────────────────────

def test_list_farmers(client):
    resp = client.get("/api/farmers")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 3


def test_get_farmer_by_id(client):
    resp = client.get("/api/farmers/farmer-001")
    assert resp.status_code == 200
    data = resp.json()
    assert data["_id"] == "farmer-001"
    assert data["district"] == "Bhavnagar"


def test_get_farmer_not_found(client):
    resp = client.get("/api/farmers/farmer-999")
    assert resp.status_code == 404


def test_list_farmers_by_district(client):
    resp = client.get("/api/farmers?district=Kutch")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["district"] == "Kutch"


# ── /api/geodata ──────────────────────────────────────────────────────────────

def test_geodata_bhavnagar(client):
    resp = client.get("/api/geodata/Bhavnagar")
    assert resp.status_code == 200
    data = resp.json()
    assert data["type"] == "FeatureCollection"
    assert len(data["features"]) == 3
    for feat in data["features"]:
        assert feat["properties"]["district"] == "Bhavnagar"


def test_geodata_kutch(client):
    resp = client.get("/api/geodata/Kutch")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["features"]) == 3


# ── /api/agents/status ────────────────────────────────────────────────────────

def test_agent_status_endpoint(client):
    resp = client.get("/api/agents/status?field_id=field-bhav-001")
    assert resp.status_code == 200
    data = resp.json()
    assert data["field_id"] == "field-bhav-001"
    assert len(data["agent_statuses"]) == 5
    for status in data["agent_statuses"]:
        assert "agent_id" in status
        assert "agent_name" in status
        assert "status" in status


# ── /api/agents/run (single field pipeline) ───────────────────────────────────

def test_run_agents_single_field(client):
    """Trigger the full 5-agent pipeline for one field — no IBM creds needed (demo mode)."""
    resp = client.post(
        "/api/agents/run",
        json={"field_id": "field-bhav-001", "trigger": "test"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["field_id"] == "field-bhav-001"
    # Dashboard entry should be populated
    entry = data.get("dashboard_entry", {})
    assert "health_score" in entry
    assert "salinity_class" in entry
    assert entry.get("is_simulated") is True


def test_run_agents_field_not_found(client):
    resp = client.post(
        "/api/agents/run",
        json={"field_id": "field-fake", "trigger": "test"},
    )
    assert resp.status_code == 404


# ── /api/crops/recommend ─────────────────────────────────────────────────────

def test_recommend_crops_for_field(client):
    resp = client.get("/api/crops/recommend/field-bhav-001")
    assert resp.status_code == 200
    data = resp.json()
    assert data["field_id"] == "field-bhav-001"
    assert "crop_recommendation" in data
    rec = data["crop_recommendation"]
    assert isinstance(rec.get("top_crops"), list)


def test_recommend_crops_not_found(client):
    resp = client.get("/api/crops/recommend/field-fake-999")
    assert resp.status_code == 404


# ── /api/irrigation ───────────────────────────────────────────────────────────

def test_get_irrigation_plan(client):
    resp = client.get("/api/irrigation/field-kutch-002")
    assert resp.status_code == 200
    data = resp.json()
    assert data["field_id"] == "field-kutch-002"
    plan = data.get("irrigation_plan", {})
    assert "irrigation_method" in plan
    assert "reclamation_steps" in plan


def test_get_irrigation_plan_not_found(client):
    resp = client.get("/api/irrigation/field-fake-999")
    assert resp.status_code == 404


# ── /api/dashboard (cache behaviour) ─────────────────────────────────────────

def test_dashboard_returns_all_districts(client):
    resp = client.get("/api/dashboard")
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_demo_data"] is True
    districts = {s["district"] for s in data["district_summaries"]}
    assert {"Bhavnagar", "Jamnagar", "Kutch"} == districts


def test_dashboard_district_filter(client):
    resp = client.get("/api/dashboard?district=Kutch")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["district_summaries"]) == 1
    assert data["district_summaries"][0]["district"] == "Kutch"
    assert len(data["fields"]) == 3


def test_dashboard_second_call_faster(client):
    """Second call should be served from cache (effectively instant)."""
    import time

    # First call — populates cache (may be slow if LLM unavailable but still fast in demo)
    resp1 = client.get("/api/dashboard?district=Bhavnagar")
    assert resp1.status_code == 200

    # Second call — should hit cache
    t0 = time.time()
    resp2 = client.get("/api/dashboard?district=Bhavnagar")
    elapsed = time.time() - t0
    assert resp2.status_code == 200
    # Cache hit should complete in <1 s
    assert elapsed < 1.0, f"Cache hit took {elapsed:.2f}s — cache may not be working"


# ── /api/salinity (reports) ───────────────────────────────────────────────────

def test_salinity_reports_empty_initially(client):
    """Before any pipeline run, the Cloudant store is empty (in-memory fallback)."""
    resp = client.get("/api/salinity/field-bhav-001?limit=5")
    assert resp.status_code == 200
    data = resp.json()
    assert "reports" in data
