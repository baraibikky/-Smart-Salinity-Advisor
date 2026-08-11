"""
backend/tests/test_salinity_monitor.py
-----------------------------------------
Unit tests for Agent 1 — Salinity Monitor.
No IBM credentials or Cloudant needed (uses demo data + mock LLM).
"""

import pytest
from agents.salinity_monitor import SalinityMonitorAgent


@pytest.fixture
def agent():
    return SalinityMonitorAgent()


# ── classify() ────────────────────────────────────────────────────────────────

def test_classify_negligible(agent):
    result = agent.classify(1.0)
    assert result["class"] == "Negligible"


def test_classify_mild(agent):
    result = agent.classify(3.0)
    assert result["class"] == "Mild"


def test_classify_moderate_lower_boundary(agent):
    result = agent.classify(4.0)
    assert result["class"] == "Moderate"


def test_classify_moderate(agent):
    result = agent.classify(6.4)
    assert result["class"] == "Moderate"


def test_classify_moderate_upper_boundary(agent):
    result = agent.classify(7.9)
    assert result["class"] == "Moderate"


def test_classify_high(agent):
    result = agent.classify(8.0)
    assert result["class"] == "High"


def test_classify_high_mid(agent):
    result = agent.classify(12.8)
    assert result["class"] == "High"


def test_classify_very_high(agent):
    result = agent.classify(18.3)
    assert result["class"] == "Very High"


def test_classify_very_high_extreme(agent):
    result = agent.classify(50.0)
    assert result["class"] == "Very High"


# ── compute_health_score() ────────────────────────────────────────────────────

def test_health_score_negligible():
    score = SalinityMonitorAgent.compute_health_score(1.0)
    assert score == 96                 # 100 - 1.0*4.5 = 95.5 → 96


def test_health_score_moderate():
    score = SalinityMonitorAgent.compute_health_score(6.4)
    assert score == 71                 # 100 - 6.4*4.5 = 71.2 → 71


def test_health_score_very_high():
    score = SalinityMonitorAgent.compute_health_score(18.3)
    assert score == 18                 # 100 - 18.3*4.5 = 17.65 → 18


def test_health_score_floor():
    score = SalinityMonitorAgent.compute_health_score(100.0)
    assert score == 0                  # clamped at 0


def test_health_score_ceiling():
    score = SalinityMonitorAgent.compute_health_score(0.0)
    assert score == 100                # clamped at 100


# ── detect_trend() ────────────────────────────────────────────────────────────

def _make_readings(ec_values: list[float]) -> list[dict]:
    """Build minimal reading dicts from a list of EC values."""
    from datetime import datetime, timedelta, timezone
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)
    return [
        {
            "timestamp": (base + timedelta(hours=i * 4)).isoformat(),
            "soil_ec_ds_m": ec,
        }
        for i, ec in enumerate(ec_values)
    ]


def test_trend_stable(agent):
    readings = _make_readings([5.0] * 180)   # 30 days at constant EC
    assert agent.detect_trend(readings) == "stable"


def test_trend_rising(agent):
    # EC rises from 4.0 to 6.0 over 30 days (50% rise — well above 10% threshold)
    import numpy as np
    ec_values = list(np.linspace(4.0, 6.0, 180))
    readings = _make_readings(ec_values)
    assert agent.detect_trend(readings) == "rising"


def test_trend_falling(agent):
    # EC falls from 8.0 to 5.0 over 30 days (37% fall)
    import numpy as np
    ec_values = list(np.linspace(8.0, 5.0, 180))
    readings = _make_readings(ec_values)
    assert agent.detect_trend(readings) == "falling"


def test_trend_empty_readings(agent):
    assert agent.detect_trend([]) == "stable"


# ── detect_intrusion() ────────────────────────────────────────────────────────

def test_no_intrusion_inland_field(agent):
    reading = {"groundwater_ec_ds_m": 15.0}
    field_def = {"is_coastal": False}
    assert agent.detect_intrusion(reading, field_def, avg_ec_30d=5.0) is False


def test_no_intrusion_low_gw_ec(agent):
    reading = {"groundwater_ec_ds_m": 6.0}
    field_def = {"is_coastal": True}
    assert agent.detect_intrusion(reading, field_def, avg_ec_30d=5.0) is False


def test_no_intrusion_small_spike(agent):
    reading = {"groundwater_ec_ds_m": 10.0}
    field_def = {"is_coastal": True}
    # 10.0 is only 11% above avg of 9.0 — below 25% threshold
    assert agent.detect_intrusion(reading, field_def, avg_ec_30d=9.0) is False


def test_intrusion_detected(agent):
    reading = {"groundwater_ec_ds_m": 14.0}
    field_def = {"is_coastal": True}
    # 14.0 is 40% above avg of 10.0 — above 25% threshold
    assert agent.detect_intrusion(reading, field_def, avg_ec_30d=10.0) is True


# ── Full agent run (with mocked LLM) ─────────────────────────────────────────

def test_agent_run_produces_salinity_report(mock_granite):
    agent = SalinityMonitorAgent()
    state = {"field_id": "field-bhav-001"}
    result = agent.run(state)

    assert "salinity_report" in result
    report = result["salinity_report"]
    assert report["field_id"] == "field-bhav-001"
    assert report["salinity_class"] in ("Negligible", "Mild", "Moderate", "High", "Very High")
    assert 0 <= report["health_score"] <= 100
    assert report["trend"] in ("rising", "stable", "falling")
    assert isinstance(report["intrusion_flag"], bool)
    assert isinstance(report["llm_summary"], str)
    assert report["is_simulated"] is True
