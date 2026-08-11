"""
backend/tests/test_crop_advisor.py
------------------------------------
Unit tests for Agent 2 — Crop Advisor.
"""

import pytest
from agents.crop_advisor import CropAdvisorAgent


@pytest.fixture
def agent():
    return CropAdvisorAgent()


def _make_state(field_id: str, ec: float, salinity_class: str, district: str) -> dict:
    return {
        "field_id": field_id,
        "_field_def": {
            "_id": field_id,
            "name": "Test Farm",
            "district": district,
            "area_ha": 2.0,
            "is_coastal": False,
        },
        "salinity_report": {
            "_id": f"report-test",
            "field_id": field_id,
            "ec_value": ec,
            "salinity_class": salinity_class,
            "trend": "stable",
            "intrusion_flag": False,
        },
    }


def test_rank_crops_moderate_bhavnagar(agent):
    crops = agent.rank_crops(ec=6.4, season="Kharif", district="Bhavnagar")
    assert len(crops) >= 1
    # All returned crops should tolerate EC 6.4
    for crop in crops:
        assert crop["ec_tolerance_min"] - 0.5 <= 6.4 <= crop["ec_tolerance_max"] + 0.5


def test_rank_crops_very_high(agent):
    # At EC 18.3, only halophytes and mangroves should appear
    crops = agent.rank_crops(ec=18.3, season="Kharif", district="Kutch")
    assert len(crops) >= 1
    for crop in crops:
        assert crop["ec_tolerance_max"] >= 15.0


def test_rank_crops_season_filter(agent):
    # Barley tolerates EC 6–10 dS/m; at EC 4.0 it is outside tolerance (4.0 < 6.0 - 0.5 = 5.5)
    # so use EC=6.5 to bring Barley into range
    rabi_crops = agent.rank_crops(ec=6.5, season="Rabi", district="Bhavnagar")
    kharif_crops = agent.rank_crops(ec=6.5, season="Kharif", district="Bhavnagar")
    rabi_names = [c["name"] for c in rabi_crops]
    kharif_names = [c["name"] for c in kharif_crops]
    # Barley is Rabi only — must appear in Rabi results
    assert "Barley" in rabi_names
    # Barley must NOT appear in Kharif results (wrong season)
    assert "Barley" not in kharif_names


def test_rank_crops_sorted_by_composite(agent):
    crops = agent.rank_crops(ec=5.0, season="Kharif", district="Bhavnagar")
    if len(crops) >= 2:
        for i in range(len(crops) - 1):
            assert crops[i]["composite_score"] >= crops[i + 1]["composite_score"]


def test_rank_crops_district_filter(agent):
    # Sugarcane is only for Bhavnagar
    kutch_crops = agent.rank_crops(ec=6.0, season="Kharif", district="Kutch")
    kutch_names = [c["name"] for c in kutch_crops]
    assert "Sugarcane" not in kutch_names


def test_ec_fit_score_optimal(agent):
    # Crop optimal at EC 7.0; field EC is 7.0 → perfect fit
    crop = {"ec_optimal": 7.0, "ec_tolerance_min": 6.0, "ec_tolerance_max": 10.0}
    score = agent._ec_fit_score(7.0, crop)
    assert score == 1.0


def test_ec_fit_score_edge(agent):
    # Crop optimal at EC 7.0; field EC is at max (10.0)
    crop = {"ec_optimal": 7.0, "ec_tolerance_min": 6.0, "ec_tolerance_max": 10.0}
    score = agent._ec_fit_score(10.0, crop)
    assert 0.0 <= score <= 1.0


def test_agent_run_produces_recommendation(mock_granite):
    agent = CropAdvisorAgent()
    state = _make_state("field-bhav-001", 6.4, "Moderate", "Bhavnagar")
    # Add salinity_report _id (required by agent)
    state["salinity_report"]["_id"] = "report-test-001"
    result = agent.run(state)

    assert "crop_recommendation" in result
    rec = result["crop_recommendation"]
    assert rec["field_id"] == "field-bhav-001"
    assert isinstance(rec["top_crops"], list)
    assert len(rec["top_crops"]) >= 1
    assert isinstance(rec["llm_advisory"], str)
    assert rec["is_simulated"] is True
