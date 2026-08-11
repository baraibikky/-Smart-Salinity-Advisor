"""
backend/agents/dashboard_agent.py
-----------------------------------
Agent 5 — Coastal Farmland Health Dashboard Agent

Responsibilities:
  - Aggregate outputs from Agents 1–4 from shared_state
  - Compute district-level health summary
  - Build GeoJSON Feature for map overlay
  - Collect trend sparkline data (last 30 readings)
  - Call Granite LLM for 2-sentence executive summary
  - Write DashboardPayload entry to shared_state["dashboard_entry"]
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from agents.base_agent import BaseAgent


class DashboardAgent(BaseAgent):
    agent_id = 5
    agent_name = "Coastal Farmland Health Dashboard Agent"
    output_key = "dashboard_entry"

    def run(self, shared_state: dict[str, Any]) -> dict[str, Any]:
        field_id = self._get_field_id(shared_state)
        self.logger.info("Agent 5 running for field_id=%s", field_id)

        field_def = shared_state.get("_field_def", {})
        salinity_report = shared_state.get("salinity_report", {})
        crop_rec = shared_state.get("crop_recommendation", {})
        irr_plan = shared_state.get("irrigation_plan", {})
        alert_rec = shared_state.get("alert_record", {})

        ec = salinity_report.get("ec_value", 0.0)
        salinity_class = salinity_report.get("salinity_class", "Unknown")
        health_score = salinity_report.get("health_score", 50)
        district = field_def.get("district", "Unknown")
        field_name = field_def.get("name", field_id)

        # ── Trend sparkline (last 30 readings) ────────────────────────────
        from data.demo_sensor_data import get_readings_for_field

        readings = get_readings_for_field(field_id, days=30, interval_hours=4)
        sparkline = [
            {"timestamp": r["timestamp"], "ec_value": r["soil_ec_ds_m"]}
            for r in readings[-30:]  # last 30 points for sparkline
        ]

        # ── GeoJSON Feature for map overlay ──────────────────────────────
        # Load geometry from district_geodata.json
        import json
        import os

        geo_path = os.path.join(
            os.path.dirname(__file__), "..", "data", "district_geodata.json"
        )
        with open(geo_path, encoding="utf-8") as f:
            geo_data = json.load(f)

        field_geometry = None
        for feature in geo_data["fields"]["features"]:
            if feature["properties"]["field_id"] == field_id:
                field_geometry = feature["geometry"]
                break

        # Colour based on salinity class (matches frontend colour scheme)
        colour_map = {
            "Negligible": "#22c55e",
            "Mild": "#eab308",
            "Moderate": "#f97316",
            "High": "#ef4444",
            "Very High": "#1c1917",
        }

        geojson_feature = {
            "type": "Feature",
            "properties": {
                "field_id": field_id,
                "name": field_name,
                "district": district,
                "salinity_class": salinity_class,
                "ec_value": ec,
                "health_score": health_score,
                "fill_colour": colour_map.get(salinity_class, "#6b7280"),
                "alert_level": alert_rec.get("alert_level"),
                "trend": salinity_report.get("trend", "stable"),
                "intrusion_flag": salinity_report.get("intrusion_flag", False),
                "is_simulated": True,
            },
            "geometry": field_geometry,
        }

        # ── Granite LLM executive summary ─────────────────────────────────
        from llm.granite_client import get_granite_client
        from llm.prompt_templates import dashboard_summary_prompt

        alert_level = alert_rec.get("alert_level", "INFO")
        llm_fallback = False
        try:
            granite = get_granite_client()
            prompt = dashboard_summary_prompt(
                district=district,
                field_count=1,
                avg_ec=ec,
                health_score=health_score,
                critical_count=1 if alert_level == "CRITICAL" else 0,
                warning_count=1 if alert_level == "WARNING" else 0,
                info_count=1 if alert_level == "INFO" else 0,
            )
            llm_exec_summary = granite.generate(prompt, max_new_tokens=200)
            if llm_exec_summary.startswith("[FALLBACK]"):
                llm_fallback = True
        except Exception as exc:
            self.logger.error("LLM call failed: %s", exc)
            llm_exec_summary = (
                f"[FALLBACK] {field_name} ({district}) shows {salinity_class} salinity "
                f"at EC {ec:.1f} dS/m with health score {health_score}/100. "
                "Please consult local agricultural extension officers for field validation."
            )
            llm_fallback = True

        # ── Assemble dashboard entry ──────────────────────────────────────
        dashboard_entry: dict[str, Any] = {
            "field_id": field_id,
            "field_name": field_name,
            "district": district,
            "health_score": health_score,
            "salinity_class": salinity_class,
            "ec_value": ec,
            "trend": salinity_report.get("trend", "stable"),
            "intrusion_flag": salinity_report.get("intrusion_flag", False),
            "alert_level": alert_level,
            "llm_executive_summary": llm_exec_summary,
            "llm_fallback": llm_fallback,
            "trend_sparkline": sparkline,
            "geojson_feature": geojson_feature,
            "salinity_report": salinity_report,
            "crop_recommendation": crop_rec,
            "irrigation_plan": irr_plan,
            "alert_record": alert_rec,
            "generated_at": datetime.now(tz=timezone.utc).isoformat(),
            "is_simulated": True,
        }

        shared_state[self.output_key] = dashboard_entry
        return shared_state
