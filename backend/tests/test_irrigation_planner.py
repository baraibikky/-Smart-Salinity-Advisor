"""
backend/tests/test_irrigation_planner.py
-----------------------------------------
Unit tests for Agent 3 — Irrigation & Reclamation Planning Agent.
"""

import pytest
from agents.irrigation_planner import (
    IrrigationPlannerAgent,
    IRRIGATION_MATRIX,
    build_reclamation_steps,
)


# ── IRRIGATION_MATRIX coverage ────────────────────────────────────────────────

def test_matrix_covers_all_classes():
    expected = {"Negligible", "Mild", "Moderate", "High", "Very High"}
    assert set(IRRIGATION_MATRIX.keys()) == expected


def test_matrix_negligible_low_leaching():
    _, _, leaching = IRRIGATION_MATRIX["Negligible"]
    assert leaching <= 10.0


def test_matrix_very_high_high_leaching():
    _, _, leaching = IRRIGATION_MATRIX["Very High"]
    assert leaching >= 30.0


def test_matrix_leaching_increases_with_salinity():
    """Higher salinity class → higher leaching fraction."""
    classes = ["Negligible", "Mild", "Moderate", "High", "Very High"]
    fractions = [IRRIGATION_MATRIX[c][2] for c in classes]
    for i in range(len(fractions) - 1):
        assert fractions[i] <= fractions[i + 1], (
            f"Leaching fraction did not increase: {classes[i]}={fractions[i]} > {classes[i+1]}={fractions[i+1]}"
        )


# ── build_reclamation_steps() ─────────────────────────────────────────────────

def test_negligible_no_steps():
    steps, cost, months = build_reclamation_steps("Negligible", area_ha=1.0, district="Bhavnagar")
    assert steps == []
    assert cost == 0
    assert months == 0


def test_mild_has_steps():
    steps, cost, months = build_reclamation_steps("Mild", area_ha=1.0, district="Bhavnagar")
    assert len(steps) >= 1
    assert months > 0
    assert cost > 0


def test_moderate_includes_gypsum():
    steps, _, _ = build_reclamation_steps("Moderate", area_ha=1.0, district="Bhavnagar")
    actions = " ".join(s["action"].lower() for s in steps)
    assert "gypsum" in actions


def test_high_includes_drainage():
    steps, _, _ = build_reclamation_steps("High", area_ha=2.0, district="Jamnagar")
    actions = " ".join(s["action"].lower() for s in steps)
    assert "drainage" in actions


def test_very_high_longest_timeline():
    _, _, mild_months = build_reclamation_steps("Mild", 1.0, "Bhavnagar")
    _, _, vh_months = build_reclamation_steps("Very High", 1.0, "Bhavnagar")
    assert vh_months > mild_months


def test_costs_scale_with_area():
    _, cost_1ha, _ = build_reclamation_steps("Moderate", area_ha=1.0, district="Bhavnagar")
    _, cost_2ha, _ = build_reclamation_steps("Moderate", area_ha=2.0, district="Bhavnagar")
    # Costs should roughly double with double the area (within rounding tolerance)
    assert cost_2ha > cost_1ha


def test_kutch_costs_higher_than_bhavnagar():
    """Kutch has a +20% logistics premium."""
    _, cost_bhav, _ = build_reclamation_steps("High", area_ha=1.0, district="Bhavnagar")
    _, cost_kutch, _ = build_reclamation_steps("High", area_ha=1.0, district="Kutch")
    assert cost_kutch > cost_bhav


def test_all_steps_have_required_keys():
    for cls in ["Mild", "Moderate", "High", "Very High"]:
        steps, _, _ = build_reclamation_steps(cls, area_ha=1.0, district="Bhavnagar")
        for step in steps:
            assert "year" in step
            assert "action" in step
            assert "cost_inr" in step
            assert step["year"] >= 1


def test_total_cost_equals_sum_of_steps():
    steps, total, _ = build_reclamation_steps("High", area_ha=2.0, district="Jamnagar")
    assert total == sum(s["cost_inr"] for s in steps)


# ── Full agent run (with mocked LLM) ─────────────────────────────────────────

def _make_state(ec: float, salinity_class: str, district: str = "Bhavnagar") -> dict:
    return {
        "field_id": "field-bhav-001",
        "_field_def": {
            "_id": "field-bhav-001",
            "name": "Test Farm",
            "district": district,
            "area_ha": 2.5,
            "is_coastal": False,
        },
        "salinity_report": {
            "_id": "report-test",
            "field_id": "field-bhav-001",
            "ec_value": ec,
            "salinity_class": salinity_class,
            "trend": "stable",
            "intrusion_flag": False,
        },
        "crop_recommendation": {
            "_id": "crop-rec-test",
            "field_id": "field-bhav-001",
            "top_crops": [{"name": "Barley"}],
        },
    }


def test_agent_run_moderate(mock_granite):
    agent = IrrigationPlannerAgent()
    state = _make_state(6.4, "Moderate")
    result = agent.run(state)

    plan = result["irrigation_plan"]
    assert plan["field_id"] == "field-bhav-001"
    assert "Drip" in plan["irrigation_method"]
    assert plan["leaching_fraction_pct"] > 0
    assert isinstance(plan["reclamation_steps"], list)
    assert plan["total_cost_inr"] >= 0
    assert plan["timeline_months"] > 0
    assert isinstance(plan["llm_action_plan"], str)
    assert plan["is_simulated"] is True


def test_agent_run_negligible_no_steps(mock_granite):
    agent = IrrigationPlannerAgent()
    state = _make_state(1.0, "Negligible")
    result = agent.run(state)

    plan = result["irrigation_plan"]
    assert plan["reclamation_steps"] == []
    assert plan["total_cost_inr"] == 0


def test_agent_run_very_high_multi_year(mock_granite):
    agent = IrrigationPlannerAgent()
    state = _make_state(18.3, "Very High", district="Kutch")
    result = agent.run(state)

    plan = result["irrigation_plan"]
    assert plan["timeline_months"] >= 48
    # At least some steps in years 4 or 5
    max_year = max(s["year"] for s in plan["reclamation_steps"])
    assert max_year >= 4
