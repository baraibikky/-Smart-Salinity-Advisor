"""
backend/agents/alert_agent.py
-------------------------------
Agent 4 — Farmer Alert & Advisory Agent

Responsibilities:
  - Evaluate salinity_report against alert thresholds
  - Determine alert level: INFO / WARNING / CRITICAL
  - Apply 24-hour duplicate suppression (check Cloudant for recent alerts)
  - Call Granite LLM to generate alert messages in EN + GU + HI
  - Stub SMS/push notification (logged to console)
  - Write AlertRecord to shared_state["alert_record"]
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from agents.base_agent import BaseAgent

logger = logging.getLogger(__name__)


def determine_alert_level(
    salinity_report: dict,
    recent_readings: list[dict] | None = None,
) -> str | None:
    """
    Evaluate whether an alert should be raised and at what level.
    Returns "INFO", "WARNING", "CRITICAL", or None (no alert needed).
    """
    salinity_class = salinity_report.get("salinity_class", "Negligible")
    ec = salinity_report.get("ec_value", 0.0)
    intrusion_flag = salinity_report.get("intrusion_flag", False)
    trend = salinity_report.get("trend", "stable")

    # CRITICAL conditions
    if salinity_class == "Very High":
        return "CRITICAL"
    if ec > 8.0:
        return "CRITICAL"
    if intrusion_flag and trend == "rising":
        return "CRITICAL"

    # WARNING conditions
    if salinity_class == "Moderate":
        return "WARNING"
    if salinity_class == "Mild" and intrusion_flag:
        return "WARNING"

    # Check 7-day rise > 20%
    if recent_readings and len(recent_readings) >= 2:
        oldest = recent_readings[0]["soil_ec_ds_m"]
        newest = recent_readings[-1]["soil_ec_ds_m"]
        if oldest > 0 and (newest - oldest) / oldest > 0.20:
            return "WARNING"

    # INFO condition: any non-negligible salinity
    if salinity_class != "Negligible":
        return "INFO"

    return None


def _check_dedup(
    db_client: Any, field_id: str, alert_level: str, dedup_hours: int = 24
) -> bool:
    """
    Return True if an alert of the same level was already generated for this
    field within the last `dedup_hours` hours (suppression window).
    """
    from config import settings

    cutoff = (
        datetime.now(tz=timezone.utc) - timedelta(hours=dedup_hours)
    ).isoformat()

    existing = db_client.query_documents(
        settings.DB_ALERTS,
        selector={
            "field_id": field_id,
            "alert_level": alert_level,
        },
        limit=10,
    )

    for doc in existing:
        ts = doc.get("timestamp", "")
        if ts >= cutoff:
            return True  # duplicate found within window
    return False


def _parse_llm_alert_messages(raw: str) -> tuple[str, str, str]:
    """
    Parse Granite response of format:
      EN: <message> | GU: <message> | HI: <message>
    Returns (en, gu, hi) strings.  Falls back to the raw string if parsing fails.
    """
    en = gu = hi = raw
    try:
        parts = {
            p.split(":")[0].strip(): ":".join(p.split(":")[1:]).strip()
            for p in raw.split("|")
            if ":" in p
        }
        en = parts.get("EN", raw)
        gu = parts.get("GU", raw)
        hi = parts.get("HI", raw)
    except Exception:
        pass
    return en, gu, hi


class AlertAgent(BaseAgent):
    agent_id = 4
    agent_name = "Farmer Alert & Advisory Agent"
    output_key = "alert_record"

    def run(self, shared_state: dict[str, Any]) -> dict[str, Any]:
        field_id = self._get_field_id(shared_state)
        self.logger.info("Agent 4 running for field_id=%s", field_id)

        salinity_report = self._get_salinity_report(shared_state)
        field_def = shared_state.get("_field_def", {})

        from config import settings
        from db.cloudant_client import get_cloudant_client

        db = get_cloudant_client()

        # ── Determine alert level ──────────────────────────────────────────
        alert_level = determine_alert_level(salinity_report)

        if alert_level is None:
            self.logger.info("No alert needed for field_id=%s (Negligible salinity)", field_id)
            shared_state[self.output_key] = {
                "_id": f"alert-none-{field_id}",
                "field_id": field_id,
                "timestamp": datetime.now(tz=timezone.utc).isoformat(),
                "alert_level": None,
                "trigger": "No threshold breached",
                "message_en": "",
                "message_gu": "",
                "message_hi": "",
                "notified": False,
            }
            return shared_state

        # ── Duplicate suppression ──────────────────────────────────────────
        if _check_dedup(db, field_id, alert_level, settings.ALERT_DEDUP_HOURS):
            self.logger.info(
                "Alert suppressed (duplicate within %dh): field=%s level=%s",
                settings.ALERT_DEDUP_HOURS, field_id, alert_level,
            )
            shared_state[self.output_key] = {"_id": f"alert-suppressed-{field_id}", "suppressed": True}
            return shared_state

        # ── Build trigger description ──────────────────────────────────────
        ec = salinity_report["ec_value"]
        salinity_class = salinity_report["salinity_class"]
        field_name = field_def.get("name", field_id)
        district = field_def.get("district", "Gujarat")
        intrusion = salinity_report.get("intrusion_flag", False)

        threshold_map = {"INFO": settings.ALERT_WARNING_EC, "WARNING": settings.ALERT_WARNING_EC, "CRITICAL": settings.ALERT_CRITICAL_EC}
        threshold = threshold_map.get(alert_level, settings.ALERT_WARNING_EC)

        trigger = (
            f"{alert_level}: EC {ec:.1f} dS/m ({salinity_class})"
            + (" + seawater intrusion detected" if intrusion else "")
        )

        # ── Granite LLM alert messages ─────────────────────────────────────
        from llm.granite_client import get_granite_client
        from llm.prompt_templates import farmer_alert_prompt

        llm_fallback = False
        try:
            granite = get_granite_client()
            prompt = farmer_alert_prompt(
                alert_level=alert_level,
                ec=ec,
                threshold=threshold,
                field_name=field_name,
                district=district,
            )
            raw_llm = granite.generate(prompt, max_new_tokens=300)
            if raw_llm.startswith("[FALLBACK]"):
                llm_fallback = True
                msg_en = msg_gu = msg_hi = raw_llm
            else:
                msg_en, msg_gu, msg_hi = _parse_llm_alert_messages(raw_llm)
        except Exception as exc:
            self.logger.error("LLM call failed: %s", exc)
            msg_en = f"[{alert_level}] {field_name}, {district}: Soil EC {ec:.1f} dS/m. Please check your field immediately."
            msg_gu = f"[{alert_level}] {field_name}, {district}: જમીનની EC {ec:.1f} dS/m. કૃપા કરી ખેતર તપાસો."
            msg_hi = f"[{alert_level}] {field_name}, {district}: मृदा EC {ec:.1f} dS/m. कृपया अपने खेत की जांच करें।"
            llm_fallback = True

        # ── Stub SMS / Push notification ───────────────────────────────────
        logger.info("[SMS_STUB] field=%s level=%s msg=%s", field_id, alert_level, msg_en[:80])

        # ── Build output document ──────────────────────────────────────────
        ts_compact = datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M")
        alert_id = f"alert-{field_id.replace('field-', '')}-{ts_compact}"

        alert_record: dict[str, Any] = {
            "_id": alert_id,
            "field_id": field_id,
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
            "alert_level": alert_level,
            "trigger": trigger,
            "message_en": msg_en,
            "message_gu": msg_gu,
            "message_hi": msg_hi,
            "notified": False,
            "ack_timestamp": None,
            "llm_fallback": llm_fallback,
            "is_simulated": True,
        }

        shared_state[self.output_key] = alert_record
        return shared_state
