"""
backend/llm/prompt_templates.py
---------------------------------
All five agent prompt templates in one place.

Each function accepts keyword arguments that map 1:1 to the plan's
{placeholder} variables and returns a fully-formed prompt string ready
to pass to GraniteClient.generate().

Keeping templates here (rather than embedded in agent files) makes it
easy to iterate on prompt quality without touching agent logic.
"""

from __future__ import annotations


# ── Agent 1 — Soil & Groundwater Salinity Monitoring Agent ────────────────

def salinity_summary_prompt(
    *,
    field_name: str,
    district: str,
    ec: float,
    salinity_class: str,
    trend: str,
    intrusion_flag: bool,
) -> str:
    """
    Prompt for Agent 1.
    Asks Granite to produce a 3-4 sentence farmer-friendly salinity summary.
    """
    intrusion_text = (
        "Yes — seawater intrusion into groundwater has been detected."
        if intrusion_flag
        else "No seawater intrusion detected at this time."
    )
    return (
        f"You are an agricultural soil expert advising a farmer in Gujarat, India.\n"
        f"Field: {field_name}, District: {district}\n"
        f"Current soil EC: {ec:.1f} dS/m — classified as {salinity_class}\n"
        f"Salinity trend over the past 30 days: {trend}\n"
        f"Seawater intrusion status: {intrusion_text}\n\n"
        f"In 3 to 4 sentences, explain what this salinity reading means for the farmer "
        f"in simple, encouraging language. Mention the main risk and one immediate action "
        f"the farmer can take. End with this disclaimer on a new line: "
        f"'Please validate these findings with your local agricultural extension officer.'"
    )


# ── Agent 2 — Salinity-Resistant Crop Advisory Agent ─────────────────────

def crop_advisory_prompt(
    *,
    ec: float,
    district: str,
    season: str,
    crop_list: list[str],
) -> str:
    """
    Prompt for Agent 2.
    Asks Granite to explain crop recommendations in farmer-friendly language.
    """
    crops_formatted = ", ".join(crop_list) if crop_list else "none suitable at current salinity"
    return (
        f"You are a crop advisory expert for Gujarat coastal agriculture.\n"
        f"Soil EC: {ec:.1f} dS/m. District: {district}. Current season: {season}.\n"
        f"Top recommended salt-tolerant crops: {crops_formatted}\n\n"
        f"In 4 to 5 sentences, explain why these crops are suitable for this salinity level, "
        f"focusing on the most economically valuable option. Include one practical cultivation "
        f"tip specifically for saline soil conditions. End with this disclaimer on a new line: "
        f"'Crop choices should be verified with your local ICAR office or Krishi Vigyan Kendra "
        f"before planting.'"
    )


# ── Agent 3 — Irrigation & Land Reclamation Planning Agent ───────────────

def reclamation_plan_prompt(
    *,
    ec: float,
    area_ha: float,
    salinity_class: str,
    reclamation_steps: list[dict],
    total_cost_inr: int,
    timeline_months: int,
) -> str:
    """
    Prompt for Agent 3.
    Asks Granite to explain the multi-year reclamation plan in plain language.
    """
    steps_text = "\n".join(
        f"  Year {step['year']}: {step['action']} — estimated cost INR {step['cost_inr']:,}"
        for step in reclamation_steps
    )
    return (
        f"You are a land reclamation expert for saline soils in Gujarat, India.\n"
        f"Field salinity: {ec:.1f} dS/m ({salinity_class}). Field area: {area_ha:.1f} hectares.\n"
        f"Reclamation plan:\n{steps_text}\n"
        f"Total estimated cost: INR {total_cost_inr:,} over {timeline_months} months.\n\n"
        f"Summarise this reclamation plan in plain language for a farmer who has no technical "
        f"background. Use simple words. Emphasise the single most impactful first step. "
        f"Be encouraging about long-term recovery. End with this disclaimer on a new line: "
        f"'Cost figures are indicative estimates. Please consult your local soil testing "
        f"laboratory and the Gujarat Agriculture Department for accurate costs.'"
    )


# ── Agent 4 — Farmer Alert & Advisory Agent ───────────────────────────────

def farmer_alert_prompt(
    *,
    alert_level: str,
    ec: float,
    threshold: float,
    field_name: str,
    district: str,
) -> str:
    """
    Prompt for Agent 4.
    Asks Granite to generate a short alert message in English, Gujarati, and Hindi.
    The response should follow the format: EN: ... | GU: ... | HI: ...
    """
    severity_description = {
        "INFO": "informational — the farmer should be aware but no urgent action needed",
        "WARNING": "moderate concern — the farmer should act within the next few days",
        "CRITICAL": "urgent — immediate action is required to prevent crop loss",
    }.get(alert_level, "unknown severity")

    return (
        f"You are a farmer advisory system generating a salinity alert.\n"
        f"Alert level: {alert_level} ({severity_description})\n"
        f"Field: {field_name}, District: {district}\n"
        f"Current soil EC: {ec:.1f} dS/m. Alert threshold exceeded: {threshold:.1f} dS/m.\n\n"
        f"Write a short, clear alert message (maximum 60 words per language) for the farmer. "
        f"Use simple language. Include: what happened, how serious it is, and one concrete "
        f"action the farmer should take now.\n\n"
        f"Generate the message in three languages in this exact format:\n"
        f"EN: [English message]\n"
        f"GU: [Gujarati message]\n"
        f"HI: [Hindi message]"
    )


# ── Agent 5 — Coastal Farmland Health Dashboard Agent ────────────────────

def dashboard_summary_prompt(
    *,
    district: str,
    field_count: int,
    avg_ec: float,
    health_score: int,
    critical_count: int,
    warning_count: int,
    info_count: int,
) -> str:
    """
    Prompt for Agent 5.
    Asks Granite to produce a concise 2-sentence dashboard executive summary.
    """
    return (
        f"You are an expert agricultural advisor producing an executive summary for a "
        f"coastal farmland health monitoring dashboard.\n"
        f"District: {district}\n"
        f"Fields analysed: {field_count}\n"
        f"Average soil EC: {avg_ec:.1f} dS/m\n"
        f"Overall health score: {health_score}/100\n"
        f"Active alerts — Critical: {critical_count}, Warning: {warning_count}, "
        f"Informational: {info_count}\n\n"
        f"Write exactly 2 sentences of executive summary for the dashboard header. "
        f"Be factual, specific, and concise. Do not use bullet points. "
        f"End with this disclaimer on a new line: "
        f"'Data is AI-generated from simulated sensors for demonstration purposes. "
        f"Validate all findings with physical soil testing before taking action.'"
    )
