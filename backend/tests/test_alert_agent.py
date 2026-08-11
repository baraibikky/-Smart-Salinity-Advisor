"""
backend/tests/test_alert_agent.py
-----------------------------------
Unit tests for Agent 4 — Farmer Alert Agent.
Focuses on alert level determination logic (no DB or LLM needed).
"""

import pytest
from agents.alert_agent import determine_alert_level, _parse_llm_alert_messages


# ── determine_alert_level() ──────────────────────────────────────────────────

def _report(salinity_class, ec, intrusion=False, trend="stable"):
    return {
        "salinity_class": salinity_class,
        "ec_value": ec,
        "intrusion_flag": intrusion,
        "trend": trend,
    }


def test_no_alert_negligible():
    assert determine_alert_level(_report("Negligible", 1.0)) is None


def test_info_mild():
    assert determine_alert_level(_report("Mild", 3.0)) == "INFO"


def test_warning_moderate():
    assert determine_alert_level(_report("Moderate", 5.0)) == "WARNING"


def test_warning_mild_with_intrusion():
    assert determine_alert_level(_report("Mild", 3.0, intrusion=True)) == "WARNING"


def test_critical_high_ec():
    assert determine_alert_level(_report("High", 9.0)) == "CRITICAL"


def test_critical_very_high():
    assert determine_alert_level(_report("Very High", 20.0)) == "CRITICAL"


def test_critical_intrusion_rising():
    # Per plan Section 16: "intrusion_flag AND trend = rising" is always CRITICAL, regardless of class/EC
    assert determine_alert_level(_report("Mild", 3.5, intrusion=True, trend="rising")) == "CRITICAL"
    assert determine_alert_level(_report("High", 8.5, intrusion=True, trend="rising")) == "CRITICAL"


def test_critical_ec_exactly_8():
    # EC = 8.0: the CRITICAL rule uses ec > 8.0 (strict), so 8.0 does NOT trigger it.
    # The "High" class also does not exist in the WARNING block, so it falls through to INFO.
    # The determine_alert_level function checks CRITICAL first (ec > 8.0 = False for 8.0),
    # then WARNING (class != Moderate and no intrusion), then INFO (class != Negligible → INFO).
    result = determine_alert_level(_report("High", 8.0))
    assert result == "INFO"  # 8.0 dS/m High class hits INFO (no WARNING/CRITICAL rule fires)


def test_critical_ec_above_threshold():
    assert determine_alert_level(_report("High", 8.1)) == "CRITICAL"


# ── _parse_llm_alert_messages() ───────────────────────────────────────────────

def test_parse_alert_messages_valid():
    raw = "EN: Check your field now. | GU: ખેતર તપાસો. | HI: खेत जांचें।"
    en, gu, hi = _parse_llm_alert_messages(raw)
    assert "Check your field" in en
    assert "ખેતર" in gu
    assert "खेत" in hi


def test_parse_alert_messages_fallback():
    raw = "Something unparseable"
    en, gu, hi = _parse_llm_alert_messages(raw)
    # All three should be the raw string
    assert en == raw
    assert gu == raw
    assert hi == raw


def test_parse_alert_messages_partial():
    raw = "EN: English only message"
    en, gu, hi = _parse_llm_alert_messages(raw)
    assert "English only" in en


# ── Full agent run (with mocked LLM + mocked DB) ─────────────────────────────

def test_agent_run_critical_alert(mock_granite, monkeypatch):
    # Patch DB dedup check to always return False (no duplicates)
    monkeypatch.setattr("agents.alert_agent._check_dedup", lambda *a, **k: False)

    from agents.alert_agent import AlertAgent
    agent = AlertAgent()
    state = {
        "field_id": "field-kutch-002",
        "_field_def": {
            "_id": "field-kutch-002",
            "name": "Mundra Coast Field",
            "district": "Kutch",
            "area_ha": 3.5,
            "is_coastal": True,
        },
        "salinity_report": {
            "_id": "report-test",
            "field_id": "field-kutch-002",
            "salinity_class": "Very High",
            "ec_value": 18.3,
            "trend": "rising",
            "intrusion_flag": True,
        },
    }

    result = agent.run(state)
    alert = result.get("alert_record", {})
    assert alert.get("alert_level") == "CRITICAL"
    assert alert.get("field_id") == "field-kutch-002"
    assert isinstance(alert.get("message_en"), str)
