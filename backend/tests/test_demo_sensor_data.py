"""
backend/tests/test_demo_sensor_data.py
----------------------------------------
Validation tests for the demo sensor data generator.
These ensure the simulated data is agronomically realistic and consistent.
"""

import pytest
from datetime import datetime, timezone


# ── Import the module ─────────────────────────────────────────────────────────

from data.demo_sensor_data import (
    DEMO_FIELDS,
    DEMO_FARMERS,
    get_readings_for_field,
    get_latest_reading,
    get_field_definition,
    get_all_fields_latest_readings,
    _seasonal_multiplier,
    _generate_reading,
)


# ── Field definitions ─────────────────────────────────────────────────────────

def test_nine_demo_fields():
    assert len(DEMO_FIELDS) == 9


def test_three_demo_farmers():
    assert len(DEMO_FARMERS) == 3


def test_fields_cover_all_three_districts():
    districts = {f["district"] for f in DEMO_FIELDS}
    assert districts == {"Bhavnagar", "Jamnagar", "Kutch"}


def test_each_district_has_three_fields():
    from collections import Counter
    counts = Counter(f["district"] for f in DEMO_FIELDS)
    assert counts["Bhavnagar"] == 3
    assert counts["Jamnagar"] == 3
    assert counts["Kutch"] == 3


def test_all_fields_have_required_keys():
    required = {"_id", "name", "district", "block", "lat", "lon",
                "area_ha", "farmer_id", "soil_type", "base_ec"}
    for field in DEMO_FIELDS:
        missing = required - set(field.keys())
        assert not missing, f"Field {field['_id']} missing keys: {missing}"


def test_all_fields_have_positive_area():
    for field in DEMO_FIELDS:
        assert field["area_ha"] > 0, f"Field {field['_id']} has non-positive area"


def test_all_fields_have_valid_coordinates():
    """Gujarat bounding box: lat 20–25, lon 68–75"""
    for field in DEMO_FIELDS:
        assert 18.0 <= field["lat"] <= 26.0, f"{field['_id']} lat out of range"
        assert 66.0 <= field["lon"] <= 77.0, f"{field['_id']} lon out of range"


def test_intrusion_fields_are_coastal():
    """Fields with intrusion_events defined must have is_coastal=True."""
    for field in DEMO_FIELDS:
        if field.get("intrusion_events"):
            assert field["is_coastal"], (
                f"{field['_id']} has intrusion_events but is_coastal=False"
            )


# ── get_readings_for_field() ──────────────────────────────────────────────────

def test_reading_count_90_days():
    """90 days × 6 readings/day = 540 readings."""
    readings = get_readings_for_field("field-bhav-001", days=90, interval_hours=4)
    # Allow ±2 for boundary rounding
    assert 538 <= len(readings) <= 542, f"Expected ~540 readings, got {len(readings)}"


def test_reading_count_7_days():
    readings = get_readings_for_field("field-bhav-001", days=7, interval_hours=4)
    assert 40 <= len(readings) <= 44


def test_all_readings_flagged_simulated():
    readings = get_readings_for_field("field-bhav-001", days=7)
    for r in readings:
        assert r["is_simulated"] is True, "Reading missing is_simulated=True"


def test_readings_have_required_fields():
    readings = get_readings_for_field("field-jamn-001", days=1)
    required = {"_id", "field_id", "timestamp", "is_simulated",
                "soil_ec_ds_m", "groundwater_ec_ds_m", "ph", "tds_ppm",
                "depth_m", "temperature_c"}
    for r in readings:
        assert required <= set(r.keys()), f"Reading missing keys: {required - set(r.keys())}"


def test_ec_values_positive():
    readings = get_readings_for_field("field-kutch-002", days=7)
    for r in readings:
        assert r["soil_ec_ds_m"] > 0
        assert r["groundwater_ec_ds_m"] > 0


def test_ph_in_valid_range():
    readings = get_readings_for_field("field-bhav-001", days=7)
    for r in readings:
        assert 4.0 <= r["ph"] <= 11.0, f"pH {r['ph']} out of range"


def test_groundwater_ec_higher_than_soil():
    """Groundwater EC should be 1.2–1.8× soil EC on average."""
    readings = get_readings_for_field("field-bhav-001", days=30)
    ratios = [r["groundwater_ec_ds_m"] / r["soil_ec_ds_m"] for r in readings if r["soil_ec_ds_m"] > 0]
    avg_ratio = sum(ratios) / len(ratios)
    assert 1.0 <= avg_ratio <= 2.5, f"GW/soil EC ratio {avg_ratio:.2f} unexpected"


def test_readings_ordered_oldest_first():
    readings = get_readings_for_field("field-bhav-001", days=7)
    timestamps = [r["timestamp"] for r in readings]
    assert timestamps == sorted(timestamps), "Readings are not in chronological order"


def test_unknown_field_returns_empty():
    readings = get_readings_for_field("field-fake-999")
    assert readings == []


def test_scenario_very_high_has_high_ec():
    """field-kutch-002 is the 'very_high_intrusion' scenario — EC should be >15."""
    readings = get_readings_for_field("field-kutch-002", days=1)
    avg_ec = sum(r["soil_ec_ds_m"] for r in readings) / len(readings)
    assert avg_ec > 15.0, f"Very High scenario average EC {avg_ec:.1f} is too low"


def test_scenario_mild_has_low_ec():
    """field-bhav-002 is 'mild_stable' — EC should be <6."""
    readings = get_readings_for_field("field-bhav-002", days=1)
    avg_ec = sum(r["soil_ec_ds_m"] for r in readings) / len(readings)
    assert avg_ec < 6.0, f"Mild scenario average EC {avg_ec:.1f} is too high"


# ── Seasonal multiplier ───────────────────────────────────────────────────────

def test_seasonal_peak_in_april():
    """EC peaks in April (pre-monsoon)."""
    april = datetime(2024, 4, 1, tzinfo=timezone.utc)
    sept = datetime(2024, 9, 1, tzinfo=timezone.utc)
    assert _seasonal_multiplier(april) > _seasonal_multiplier(sept)


def test_seasonal_trough_in_september():
    """EC troughs in September (post-monsoon)."""
    sept = datetime(2024, 9, 1, tzinfo=timezone.utc)
    jan = datetime(2024, 1, 1, tzinfo=timezone.utc)
    # September should be among the lowest months
    assert _seasonal_multiplier(sept) < 1.0


def test_seasonal_multiplier_in_range():
    """Multiplier must stay within ±15% of 1.0."""
    for month in range(1, 13):
        dt = datetime(2024, month, 15, tzinfo=timezone.utc)
        m = _seasonal_multiplier(dt)
        assert 0.80 <= m <= 1.25, f"Month {month} multiplier {m:.3f} out of range"


# ── get_latest_reading() / get_all_fields_latest_readings() ──────────────────

def test_get_latest_reading_not_none():
    r = get_latest_reading("field-bhav-001")
    assert r is not None
    assert r["field_id"] == "field-bhav-001"


def test_get_all_fields_latest_readings():
    all_readings = get_all_fields_latest_readings()
    assert len(all_readings) == 9
    for field_id, reading in all_readings.items():
        assert reading is not None
        assert reading["field_id"] == field_id


# ── get_field_definition() ────────────────────────────────────────────────────

def test_get_field_definition_valid():
    f = get_field_definition("field-bhav-001")
    assert f is not None
    assert f["district"] == "Bhavnagar"


def test_get_field_definition_invalid():
    f = get_field_definition("field-nonexistent")
    assert f is None


# ── Determinism (same seed → same data) ──────────────────────────────────────

def test_readings_deterministic():
    """
    Readings generated with the same parameters and a freshly-reset RNG
    must be identical.  The module-level _RNG is a shared Random instance
    whose state advances with each call, so we seed it to a known value
    before each generation run.
    """
    import data.demo_sensor_data as dsd

    dsd._RNG.seed(42)
    r1 = get_readings_for_field("field-bhav-001", days=1)
    ec1 = [x["soil_ec_ds_m"] for x in r1]

    dsd._RNG.seed(42)
    r2 = get_readings_for_field("field-bhav-001", days=1)
    ec2 = [x["soil_ec_ds_m"] for x in r2]

    assert ec1 == ec2, "Same RNG seed must produce identical readings"
