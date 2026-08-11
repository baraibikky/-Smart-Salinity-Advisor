"""
backend/agents/irrigation_planner.py
--------------------------------------
Agent 3 — Irrigation & Land Reclamation Planning Agent

Responsibilities:
  - Read salinity_report and crop_recommendation from shared_state
  - Select irrigation method from decision matrix
  - Compute leaching requirement fraction
  - Build multi-year reclamation step list with cost estimates
  - Call Granite LLM to narrate the reclamation plan
  - Write IrrigationReclamationPlan to shared_state["irrigation_plan"]
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from agents.base_agent import BaseAgent


# ── Decision matrix ──────────────────────────────────────────────────────────
# Salinity class → (primary_method, notes, leaching_fraction_pct)
IRRIGATION_MATRIX: dict[str, tuple[str, str, float]] = {
    "Negligible": (
        "Drip Irrigation (recommended)",
        "Standard farming practices applicable. Drip preferred for water efficiency.",
        5.0,
    ),
    "Mild": (
        "Drip Irrigation",
        "Avoid overhead sprinkler — salt spray causes leaf burn. Use drip or furrow.",
        10.0,
    ),
    "Moderate": (
        "Drip Irrigation with leaching",
        "Add 15–20% leaching fraction to flush salt below root zone. Subsurface drip preferred.",
        17.0,
    ),
    "High": (
        "Subsurface Drip Irrigation",
        "Mandatory subsurface drainage installation. Flood/sprinkler irrigation will worsen salinity.",
        25.0,
    ),
    "Very High": (
        "Phased leaching only — no production crops",
        "No irrigation for crop production until EC falls below 8 dS/m. Use freshwater for leaching cycles only.",
        35.0,
    ),
}


# ── Reclamation plan builder ──────────────────────────────────────────────────

def build_reclamation_steps(
    salinity_class: str, area_ha: float, district: str
) -> tuple[list[dict], int, int]:
    """
    Return (steps, total_cost_inr, timeline_months) for a reclamation plan.
    Costs are district-adjusted (Kutch +20% logistics premium).
    """
    logistics_factor = 1.2 if district == "Kutch" else 1.0

    def cost(base: int) -> int:
        return round(base * area_ha * logistics_factor / 100) * 100  # round to nearest 100

    plans: dict[str, tuple[list[dict], int]] = {
        "Negligible": ([], 0),
        "Mild": (
            [
                {"year": 1, "action": "Organic mulching (straw/compost 3 t/ha)",
                 "cost_inr": cost(6000), "notes": "Reduces surface evaporation and salt crystallisation"},
                {"year": 1, "action": "Green manuring with dhaincha",
                 "cost_inr": cost(5000), "notes": "Plough in at flowering; N-fixation improves soil structure"},
            ],
            12,
        ),
        "Moderate": (
            [
                {"year": 1, "action": "Gypsum application 3 t/ha",
                 "cost_inr": cost(9000), "notes": "Replaces Na+ on soil colloids; improves water penetration"},
                {"year": 1, "action": "Install subsurface drainage (shallow tile drains 0.6 m)",
                 "cost_inr": cost(45000), "notes": "Allows leached salts to drain away from root zone"},
                {"year": 2, "action": "Leaching programme — 1000 mm excess irrigation",
                 "cost_inr": cost(22000), "notes": "Apply 4 flood cycles; drain fully between each"},
                {"year": 2, "action": "Green manuring with dhaincha",
                 "cost_inr": cost(5000), "notes": "Rebuilds soil organic matter; nitrogen fixation"},
                {"year": 3, "action": "Shift to recommended cash crop",
                 "cost_inr": cost(15000), "notes": "Cotton or groundnut as soil health permits"},
            ],
            36,
        ),
        "High": (
            [
                {"year": 1, "action": "Gypsum application 5 t/ha",
                 "cost_inr": cost(14000), "notes": "High gypsum dose for severe salt displacement"},
                {"year": 1, "action": "Install subsurface tile drainage (0.9 m depth)",
                 "cost_inr": cost(65000), "notes": "Deep drainage critical; prevents re-salinisation"},
                {"year": 2, "action": "Leaching programme — 1200 mm excess irrigation (4 cycles)",
                 "cost_inr": cost(28000), "notes": "Allow 2 weeks between cycles for drainage"},
                {"year": 2, "action": "Green manuring with dhaincha",
                 "cost_inr": cost(5000), "notes": "Salt-tolerant green manure; improves soil OM"},
                {"year": 2, "action": "Compost application 5 t/ha",
                 "cost_inr": cost(10000), "notes": "Improves soil water-holding capacity"},
                {"year": 3, "action": "Forage crop cultivation (barley silage)",
                 "cost_inr": cost(8000), "notes": "Rebuilds soil microbiome; income from fodder"},
                {"year": 4, "action": "Gradual transition to cash crop",
                 "cost_inr": cost(15000), "notes": "Cotton or groundnut when EC < 6 dS/m confirmed"},
            ],
            48,
        ),
        "Very High": (
            [
                {"year": 1, "action": "Gypsum application 5 t/ha (initial dose)",
                 "cost_inr": cost(14000), "notes": "Must be followed immediately by drainage and leaching"},
                {"year": 1, "action": "Install deep subsurface drainage (0.9–1.2 m depth)",
                 "cost_inr": cost(80000), "notes": "Deep drains essential for extreme salinity removal"},
                {"year": 1, "action": "Leaching cycle 1 — 1200 mm water (4 flood applications)",
                 "cost_inr": cost(32000), "notes": "Use freshwater; allow full drainage between cycles"},
                {"year": 2, "action": "Leaching cycle 2 — 1000 mm water",
                 "cost_inr": cost(26000), "notes": "Second year leaching; monitor EC every 2 months"},
                {"year": 2, "action": "Green manuring (dhaincha) and compost 8 t/ha",
                 "cost_inr": cost(18000), "notes": "Begin rebuilding soil organic matter"},
                {"year": 3, "action": "Halophyte / salt-tolerant forage crop cultivation",
                 "cost_inr": cost(6000), "notes": "Suaeda or barley for livestock feed; carbon sequestration"},
                {"year": 4, "action": "Bio-fertiliser inoculation + compost 5 t/ha",
                 "cost_inr": cost(14000), "notes": "Rebuild soil microbial life; improves N availability"},
                {"year": 5, "action": "Introduce target cash crop on reclaimed areas",
                 "cost_inr": cost(15000), "notes": "Begin with small test plot; expand as EC drops"},
            ],
            60,
        ),
    }

    steps, timeline_months = plans.get(salinity_class, plans["Negligible"])
    total_cost = sum(s["cost_inr"] for s in steps)
    return steps, total_cost, timeline_months


# ── Agent ─────────────────────────────────────────────────────────────────────

class IrrigationPlannerAgent(BaseAgent):
    agent_id = 3
    agent_name = "Irrigation & Land Reclamation Planning Agent"
    output_key = "irrigation_plan"

    def run(self, shared_state: dict[str, Any]) -> dict[str, Any]:
        field_id = self._get_field_id(shared_state)
        self.logger.info("Agent 3 running for field_id=%s", field_id)

        salinity_report = self._get_salinity_report(shared_state)
        field_def = shared_state.get("_field_def", {})

        ec: float = salinity_report["ec_value"]
        salinity_class: str = salinity_report["salinity_class"]
        district: str = field_def.get("district", "Bhavnagar")
        area_ha: float = field_def.get("area_ha", 1.0)

        # ── Irrigation method ──────────────────────────────────────────────
        method, irrigation_notes, leaching_fraction = IRRIGATION_MATRIX.get(
            salinity_class, IRRIGATION_MATRIX["Moderate"]
        )

        # ── Reclamation plan ───────────────────────────────────────────────
        steps, total_cost_inr, timeline_months = build_reclamation_steps(
            salinity_class, area_ha, district
        )

        # ── Granite LLM action plan ────────────────────────────────────────
        from llm.granite_client import get_granite_client
        from llm.prompt_templates import reclamation_plan_prompt

        llm_fallback = False
        try:
            granite = get_granite_client()
            prompt = reclamation_plan_prompt(
                ec=ec,
                area_ha=area_ha,
                salinity_class=salinity_class,
                reclamation_steps=steps,
                total_cost_inr=total_cost_inr,
                timeline_months=timeline_months,
            )
            llm_action_plan = granite.generate(prompt)
            if llm_action_plan.startswith("[FALLBACK]"):
                llm_fallback = True
        except Exception as exc:
            self.logger.error("LLM call failed: %s", exc)
            llm_action_plan = (
                f"[FALLBACK] Reclamation plan for {salinity_class} salinity "
                f"({ec:.1f} dS/m, {area_ha:.1f} ha): "
                f"Estimated cost INR {total_cost_inr:,} over {timeline_months} months. "
                "Please consult your local soil testing laboratory for accurate guidance."
            )
            llm_fallback = True

        # ── Build output document ──────────────────────────────────────────
        ts_compact = datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M")
        plan_id = f"irr-plan-{field_id.replace('field-', '')}-{ts_compact}"

        plan: dict[str, Any] = {
            "_id": plan_id,
            "field_id": field_id,
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
            "irrigation_method": method,
            "irrigation_notes": irrigation_notes,
            "leaching_fraction_pct": leaching_fraction,
            "reclamation_steps": steps,
            "total_cost_inr": total_cost_inr,
            "timeline_months": timeline_months,
            "llm_action_plan": llm_action_plan,
            "llm_fallback": llm_fallback,
            "is_simulated": True,
        }

        shared_state[self.output_key] = plan
        return shared_state
