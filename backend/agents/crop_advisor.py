"""
backend/agents/crop_advisor.py
--------------------------------
Agent 2 — Salinity-Resistant Crop Advisory Agent

Responsibilities:
  - Read salinity_report from shared_state (Agent 1 output)
  - Load crop knowledge base
  - Filter crops by EC tolerance, season, district suitability
  - Rank by composite score (market_value × 0.4 + ec_fit × 0.35 + water_efficiency × 0.25)
  - Call Granite LLM for farmer-friendly advisory narrative
  - Write CropRecommendation to shared_state["crop_recommendation"]
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

from agents.base_agent import BaseAgent


def _current_season() -> str:
    """Return the current agricultural season based on UTC month."""
    month = datetime.now(tz=timezone.utc).month
    if 6 <= month <= 10:
        return "Kharif"
    elif 11 <= month <= 3 or month == 3:
        return "Rabi"
    return "Zaid"


class CropAdvisorAgent(BaseAgent):
    agent_id = 2
    agent_name = "Salinity-Resistant Crop Advisory Agent"
    output_key = "crop_recommendation"

    _CROP_DB: list[dict] | None = None

    def __init__(self) -> None:
        super().__init__()
        self._load_crop_db()

    @classmethod
    def _load_crop_db(cls) -> None:
        if cls._CROP_DB is not None:
            return
        data_dir = os.path.join(os.path.dirname(__file__), "..", "data")
        path = os.path.join(data_dir, "crop_knowledge_base.json")
        with open(path, encoding="utf-8") as f:
            cls._CROP_DB = json.load(f)["crops"]

    # ── Ranking helpers ────────────────────────────────────────────────────

    @staticmethod
    def _ec_fit_score(ec: float, crop: dict) -> float:
        """
        How well does the field EC fit within this crop's tolerance range?
        1.0 = perfect (EC == optimal); 0.0 = at the edge of tolerance.
        """
        ec_range = crop["ec_tolerance_max"] - crop["ec_tolerance_min"]
        if ec_range == 0:
            return 1.0
        return max(0.0, 1.0 - abs(ec - crop["ec_optimal"]) / ec_range)

    def rank_crops(
        self, ec: float, season: str, district: str
    ) -> list[dict]:
        """
        Filter and rank crops for given EC / season / district.
        Returns list of enriched crop dicts (top-N by composite score).
        """
        suitable: list[dict] = []

        for crop in self._CROP_DB:
            # EC tolerance filter (allow crops within ±0.5 of their range)
            if ec < crop["ec_tolerance_min"] - 0.5:
                continue  # field too saline for this crop
            if ec > crop["ec_tolerance_max"] + 0.5:
                continue  # crop does not tolerate this salinity

            # Season filter
            if season not in crop["seasons"]:
                continue

            # District filter
            if district not in crop["district_suitability"]:
                continue

            ec_fit = self._ec_fit_score(ec, crop)
            composite = (
                crop["market_value_score"] / 10.0 * 0.40
                + ec_fit * 0.35
                + crop["water_efficiency"] / 10.0 * 0.25
            )

            enriched = {**crop, "ec_fit_score": round(ec_fit, 3), "composite_score": round(composite, 3)}
            suitable.append(enriched)

        # Sort descending by composite score
        suitable.sort(key=lambda c: c["composite_score"], reverse=True)
        return suitable[:5]

    # ── Main run ───────────────────────────────────────────────────────────

    def run(self, shared_state: dict[str, Any]) -> dict[str, Any]:
        field_id = self._get_field_id(shared_state)
        self.logger.info("Agent 2 running for field_id=%s", field_id)

        salinity_report = self._get_salinity_report(shared_state)
        field_def = shared_state.get("_field_def", {})

        ec: float = salinity_report["ec_value"]
        district: str = field_def.get("district", "Bhavnagar")
        season: str = _current_season()

        # ── Rank crops ─────────────────────────────────────────────────────
        top_crops = self.rank_crops(ec, season, district)

        if not top_crops:
            # Absolute fallback: forage crops survive almost anything
            top_crops = [c for c in self._CROP_DB if c["name"] in ("Forage / Fodder Crops", "Halophytes / Saline Grass")]

        # ── Build crop list for LLM prompt ────────────────────────────────
        crop_names = [c["name"] for c in top_crops]

        # ── Granite LLM advisory ──────────────────────────────────────────
        from llm.granite_client import get_granite_client
        from llm.prompt_templates import crop_advisory_prompt

        llm_fallback = False
        try:
            granite = get_granite_client()
            prompt = crop_advisory_prompt(
                ec=ec,
                district=district,
                season=season,
                crop_list=crop_names,
            )
            llm_advisory = granite.generate(prompt)
            if llm_advisory.startswith("[FALLBACK]"):
                llm_fallback = True
        except Exception as exc:
            self.logger.error("LLM call failed: %s", exc)
            names_str = ", ".join(crop_names) if crop_names else "salt-tolerant forage crops"
            llm_advisory = (
                f"[FALLBACK] Recommended crops for EC {ec:.1f} dS/m in {district}: "
                f"{names_str}. These crops are selected for their salt tolerance. "
                "Please verify with your Krishi Vigyan Kendra."
            )
            llm_fallback = True

        # ── Build output document ──────────────────────────────────────────
        ts_compact = datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M")
        rec_id = f"crop-rec-{field_id.replace('field-', '')}-{ts_compact}"

        recommendation: dict[str, Any] = {
            "_id": rec_id,
            "field_id": field_id,
            "report_id": salinity_report["_id"],
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
            "season": season,
            "top_crops": [
                {
                    "name": c["name"],
                    "ec_tolerance_range": f"{c['ec_tolerance_min']}–{c['ec_tolerance_max']} dS/m",
                    "ec_optimal": c["ec_optimal"],
                    "season": ", ".join(c["seasons"]),
                    "market_value": (
                        "High" if c["market_value_score"] >= 8
                        else "Medium" if c["market_value_score"] >= 5
                        else "Low"
                    ),
                    "water_efficiency_score": c["water_efficiency"],
                    "composite_score": c["composite_score"],
                    "notes": c["notes"],
                }
                for c in top_crops
            ],
            "llm_advisory": llm_advisory,
            "llm_fallback": llm_fallback,
            "is_simulated": True,
        }

        shared_state[self.output_key] = recommendation
        return shared_state
