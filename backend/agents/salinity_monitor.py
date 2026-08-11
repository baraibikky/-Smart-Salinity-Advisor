"""
backend/agents/salinity_monitor.py
------------------------------------
Agent 1 — Soil & Groundwater Salinity Monitoring Agent

Responsibilities:
  - Fetch latest sensor reading for the field (from demo data or Cloudant)
  - Classify salinity level using thresholds from salinity_thresholds.json
  - Detect trend (rising / stable / falling) using 30-day rolling window
  - Detect seawater intrusion events
  - Compute health score (0–100)
  - Call Granite LLM to generate farmer-friendly summary
  - Write SalinityReport to shared_state["salinity_report"]
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

from agents.base_agent import BaseAgent


class SalinityMonitorAgent(BaseAgent):
    agent_id = 1
    agent_name = "Soil & Groundwater Salinity Monitoring Agent"
    output_key = "salinity_report"

    # EC class thresholds (loaded once at class level)
    _THRESHOLDS: list[dict] | None = None

    def __init__(self) -> None:
        super().__init__()
        self._load_thresholds()

    @classmethod
    def _load_thresholds(cls) -> None:
        if cls._THRESHOLDS is not None:
            return
        data_dir = os.path.join(os.path.dirname(__file__), "..", "data")
        path = os.path.join(data_dir, "salinity_thresholds.json")
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        cls._THRESHOLDS = data["classes"]

    # ── Classification helpers ─────────────────────────────────────────────

    def classify(self, ec: float) -> dict:
        """Return the salinity class dict for a given EC value."""
        for cls_def in self._THRESHOLDS:
            if cls_def["ec_min"] <= ec < cls_def["ec_max"]:
                return cls_def
        # Fallback: Very High
        return self._THRESHOLDS[-1]

    @staticmethod
    def compute_health_score(ec: float) -> int:
        """health_score = max(0, min(100, round(100 - ec * 4.5)))"""
        return max(0, min(100, round(100 - ec * 4.5)))

    def detect_trend(
        self, readings: list[dict], recent_days: int = 7, baseline_days: int = 23
    ) -> str:
        """
        Compare average EC of the last `recent_days` vs the preceding
        `baseline_days`.  Returns "rising", "falling", or "stable".
        """
        if not readings:
            return "stable"

        sorted_readings = sorted(readings, key=lambda r: r["timestamp"])
        recent = sorted_readings[-recent_days * 6:]       # 6 readings/day
        baseline = sorted_readings[-(recent_days + baseline_days) * 6: -recent_days * 6]

        if not recent:
            return "stable"

        avg_recent = sum(r["soil_ec_ds_m"] for r in recent) / len(recent)

        if not baseline:
            return "stable"

        avg_baseline = sum(r["soil_ec_ds_m"] for r in baseline) / len(baseline)

        if avg_baseline == 0:
            return "stable"

        change_pct = (avg_recent - avg_baseline) / avg_baseline * 100

        if change_pct > 10:
            return "rising"
        elif change_pct < -10:
            return "falling"
        return "stable"

    @staticmethod
    def detect_intrusion(reading: dict, field_def: dict, avg_ec_30d: float) -> bool:
        """
        Flag seawater intrusion if:
          - field is coastal (is_coastal=True)
          - groundwater EC > 8.0 dS/m
          - groundwater EC is >25% above 30-day average
        """
        if not field_def.get("is_coastal", False):
            return False
        gw_ec = reading.get("groundwater_ec_ds_m", 0.0)
        if gw_ec <= 8.0:
            return False
        if avg_ec_30d == 0:
            return False
        return (gw_ec - avg_ec_30d) / avg_ec_30d > 0.25

    # ── Main run ───────────────────────────────────────────────────────────

    def run(self, shared_state: dict[str, Any]) -> dict[str, Any]:
        field_id = self._get_field_id(shared_state)
        self.logger.info("Agent 1 running for field_id=%s", field_id)

        # ── Fetch readings ────────────────────────────────────────────────
        from config import settings
        from data.demo_sensor_data import (
            get_readings_for_field,
            get_field_definition,
            get_latest_reading,
        )

        field_def = get_field_definition(field_id)
        if field_def is None:
            raise ValueError(f"Unknown field_id: {field_id}")

        # 30-day history for trend detection
        readings_30d = get_readings_for_field(field_id, days=30)
        latest = readings_30d[-1] if readings_30d else get_latest_reading(field_id)

        if latest is None:
            raise RuntimeError(f"No readings available for field_id={field_id}")

        ec_value: float = latest["soil_ec_ds_m"]
        gw_ec: float = latest["groundwater_ec_ds_m"]
        timestamp: str = latest["timestamp"]

        # ── Classification & health score ─────────────────────────────────
        cls_def = self.classify(ec_value)
        salinity_class: str = cls_def["class"]
        health_score = self.compute_health_score(ec_value)

        # ── Trend detection ───────────────────────────────────────────────
        trend = self.detect_trend(readings_30d)

        # ── Intrusion detection ───────────────────────────────────────────
        avg_ec_30d = (
            sum(r["soil_ec_ds_m"] for r in readings_30d) / len(readings_30d)
            if readings_30d else ec_value
        )
        intrusion_flag = self.detect_intrusion(latest, field_def, avg_ec_30d)

        # ── Granite LLM summary ────────────────────────────────────────────
        from llm.granite_client import get_granite_client
        from llm.prompt_templates import salinity_summary_prompt

        llm_fallback = False
        try:
            granite = get_granite_client()
            prompt = salinity_summary_prompt(
                field_name=field_def["name"],
                district=field_def["district"],
                ec=ec_value,
                salinity_class=salinity_class,
                trend=trend,
                intrusion_flag=intrusion_flag,
            )
            llm_summary = granite.generate(prompt)
            if llm_summary.startswith("[FALLBACK]"):
                llm_fallback = True
        except Exception as exc:
            self.logger.error("LLM call failed: %s", exc)
            llm_summary = (
                f"[FALLBACK] Field shows {salinity_class} salinity "
                f"(EC {ec_value:.1f} dS/m, trend: {trend}). "
                "Please consult your agricultural extension officer."
            )
            llm_fallback = True

        # ── Build document _id ─────────────────────────────────────────────
        ts_compact = datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M")
        report_id = f"report-{field_id.replace('field-', '')}-{ts_compact}"

        report: dict[str, Any] = {
            "_id": report_id,
            "field_id": field_id,
            "timestamp": timestamp,
            "salinity_class": salinity_class,
            "ec_value": ec_value,
            "groundwater_ec": gw_ec,
            "trend": trend,
            "intrusion_flag": intrusion_flag,
            "health_score": health_score,
            "llm_summary": llm_summary,
            "llm_fallback": llm_fallback,
            "agent_version": "1.0",
            "is_simulated": True,
        }

        shared_state[self.output_key] = report
        shared_state["_latest_reading"] = latest
        shared_state["_field_def"] = field_def
        return shared_state
