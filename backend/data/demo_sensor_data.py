"""
backend/data/demo_sensor_data.py
----------------------------------
Simulated / demo sensor data generator.

⚠ ALL DATA GENERATED HERE IS SIMULATED.
  Every reading has is_simulated=True and the frontend shows a persistent
  "DEMO MODE" banner.  This module is the ONLY thing that changes when
  real IoT sensors are wired up.

Design
------
- 9 fields across 3 districts (Bhavnagar, Jamnagar, Kutch)
- 90 days of historical readings at 4-hour intervals
  = 90 × 6 = 540 readings per field = 4,860 readings total
- Each field has a characteristic scenario (see DEMO_FIELDS below)
- Seasonal variation, random noise, and intrusion spikes are applied
- All values are agronomically realistic for Gujarat coastal conditions

Seeding
-------
Call seed_all_demo_data(db_client) once at startup to populate Cloudant
(or the in-memory store) if records don't exist yet.

Stand-alone generation (no DB)
-------------------------------
readings = get_readings_for_field("field-bhav-001", days=30)
"""

from __future__ import annotations

import hashlib
import logging
import math
import random
from datetime import datetime, timedelta, timezone
from typing import Any

logger = logging.getLogger(__name__)

# ── Reproducible randomness ───────────────────────────────────────────────────
# Using a seeded RNG so generated data is deterministic across restarts.
_RNG = random.Random(42)


# ── Demo field definitions ────────────────────────────────────────────────────

DEMO_FIELDS: list[dict[str, Any]] = [
    # ── Bhavnagar ─────────────────────────────────────────────────────────────
    {
        "_id": "field-bhav-001",
        "name": "Mahuva Farm A",
        "district": "Bhavnagar",
        "block": "Mahuva",
        "lat": 20.7941,
        "lon": 72.0958,
        "area_ha": 2.5,
        "farmer_id": "farmer-001",
        "soil_type": "Coastal Alluvial",
        "is_coastal": True,
        "base_ec": 6.4,
        "scenario": "moderate_rising",
        "trend_direction": +0.008,   # dS/m increase per day
        "intrusion_events": [],      # list of (day_offset, spike_multiplier)
    },
    {
        "_id": "field-bhav-002",
        "name": "Sihor Cotton Field",
        "district": "Bhavnagar",
        "block": "Sihor",
        "lat": 21.7225,
        "lon": 71.9636,
        "area_ha": 3.0,
        "farmer_id": "farmer-001",
        "soil_type": "Black Soil",
        "is_coastal": False,
        "base_ec": 3.1,
        "scenario": "mild_stable",
        "trend_direction": 0.0,
        "intrusion_events": [],
    },
    {
        "_id": "field-bhav-003",
        "name": "Bhavnagar Coast A",
        "district": "Bhavnagar",
        "block": "Ghogha",
        "lat": 21.4706,
        "lon": 72.1540,
        "area_ha": 1.8,
        "farmer_id": "farmer-001",
        "soil_type": "Coastal Alluvial",
        "is_coastal": True,
        "base_ec": 12.8,
        "scenario": "high_intrusion",
        "trend_direction": +0.005,
        "intrusion_events": [(20, 1.30), (55, 1.35)],
    },
    # ── Jamnagar ──────────────────────────────────────────────────────────────
    {
        "_id": "field-jamn-001",
        "name": "Lalpur Groundnut",
        "district": "Jamnagar",
        "block": "Lalpur",
        "lat": 22.4123,
        "lon": 70.0582,
        "area_ha": 4.0,
        "farmer_id": "farmer-002",
        "soil_type": "Sandy Loam",
        "is_coastal": False,
        "base_ec": 4.7,
        "scenario": "moderate_stable",
        "trend_direction": 0.001,
        "intrusion_events": [],
    },
    {
        "_id": "field-jamn-002",
        "name": "Dwarka Sesame",
        "district": "Jamnagar",
        "block": "Dwarka",
        "lat": 22.2395,
        "lon": 68.9677,
        "area_ha": 2.0,
        "farmer_id": "farmer-002",
        "soil_type": "Coastal Alluvial",
        "is_coastal": True,
        "base_ec": 8.9,
        "scenario": "high_rising",
        "trend_direction": +0.012,
        "intrusion_events": [(30, 1.25)],
    },
    {
        "_id": "field-jamn-003",
        "name": "Jamnagar City Farm",
        "district": "Jamnagar",
        "block": "Jamnagar",
        "lat": 22.4707,
        "lon": 70.0577,
        "area_ha": 1.5,
        "farmer_id": "farmer-002",
        "soil_type": "Sandy Loam",
        "is_coastal": False,
        "base_ec": 2.3,
        "scenario": "mild_falling",
        "trend_direction": -0.006,
        "intrusion_events": [],
    },
    # ── Kutch ─────────────────────────────────────────────────────────────────
    {
        "_id": "field-kutch-001",
        "name": "Banni Forage A",
        "district": "Kutch",
        "block": "Bhuj",
        "lat": 23.2519,
        "lon": 69.6669,
        "area_ha": 6.0,
        "farmer_id": "farmer-003",
        "soil_type": "Saline-Alkaline (Banni)",
        "is_coastal": False,
        "base_ec": 14.6,
        "scenario": "high_stable",
        "trend_direction": 0.002,
        "intrusion_events": [],
    },
    {
        "_id": "field-kutch-002",
        "name": "Mundra Coast Field",
        "district": "Kutch",
        "block": "Mundra",
        "lat": 22.8405,
        "lon": 69.7259,
        "area_ha": 3.5,
        "farmer_id": "farmer-003",
        "soil_type": "Coastal Muddy",
        "is_coastal": True,
        "base_ec": 18.3,
        "scenario": "very_high_intrusion",
        "trend_direction": +0.010,
        "intrusion_events": [(10, 1.40), (45, 1.38), (75, 1.42)],
    },
    {
        "_id": "field-kutch-003",
        "name": "Rann Edge Field",
        "district": "Kutch",
        "block": "Nakhatrana",
        "lat": 23.3323,
        "lon": 69.2547,
        "area_ha": 5.0,
        "farmer_id": "farmer-003",
        "soil_type": "Saline-Alkaline (Banni)",
        "is_coastal": False,
        "base_ec": 9.2,
        "scenario": "high_rising",
        "trend_direction": +0.009,
        "intrusion_events": [],
    },
]


DEMO_FARMERS: list[dict[str, Any]] = [
    {
        "_id": "farmer-001",
        "name": "Rameshbhai Patel",
        "phone": "+91-9800000001",
        "district": "Bhavnagar",
        "field_ids": ["field-bhav-001", "field-bhav-002", "field-bhav-003"],
        "language_pref": "gu",
        "alert_channels": ["sms", "app"],
    },
    {
        "_id": "farmer-002",
        "name": "Jayaben Desai",
        "phone": "+91-9800000002",
        "district": "Jamnagar",
        "field_ids": ["field-jamn-001", "field-jamn-002", "field-jamn-003"],
        "language_pref": "gu",
        "alert_channels": ["app"],
    },
    {
        "_id": "farmer-003",
        "name": "Hussainbhai Sindhi",
        "phone": "+91-9800000003",
        "district": "Kutch",
        "field_ids": ["field-kutch-001", "field-kutch-002", "field-kutch-003"],
        "language_pref": "hi",
        "alert_channels": ["sms", "app"],
    },
]


# ── Seasonal EC multiplier ────────────────────────────────────────────────────

def _seasonal_multiplier(dt: datetime) -> float:
    """
    Return a multiplier (0.85 – 1.15) that reflects seasonal salinity variation
    in Gujarat's coastal belt.

    Salinity peaks in April–May (pre-monsoon, high evaporation) and troughs
    in September–October (post-monsoon, freshwater recharge).

    Formula uses a cosine wave offset so that:
      - Month 4 (April)     → peak  (+15%)
      - Month 9 (September) → trough (–15%)
    """
    # Month 1–12 → angle in radians, peak at month 4
    month = dt.month
    phase = (month - 4) * (2 * math.pi / 12)   # 0 at April, full cycle over 12 months
    return 1.0 + 0.15 * math.cos(phase)


# ── Intrusion spike lookup ────────────────────────────────────────────────────

def _intrusion_multiplier(
    day_offset: int,
    field_def: dict,
    window: int = 3,
) -> float:
    """
    Return a multiplier >1.0 if the given day_offset is within `window` days
    of a defined intrusion event for this field.
    """
    for event_day, spike in field_def.get("intrusion_events", []):
        if abs(day_offset - event_day) <= window:
            # Taper the spike: full at centre, half at ±window
            taper = 1.0 - (abs(day_offset - event_day) / (window + 1))
            return 1.0 + (spike - 1.0) * taper
    return 1.0


# ── Core reading generator ────────────────────────────────────────────────────

def _generate_reading(
    field_def: dict,
    dt: datetime,
    day_offset: int,
) -> dict[str, Any]:
    """
    Generate one sensor reading for a field at a specific datetime.

    Parameters
    ----------
    field_def   : One of the DEMO_FIELDS entries.
    dt          : The timestamp for this reading.
    day_offset  : How many days from the start of the 90-day window (0-based).
    """
    base_ec: float = field_def["base_ec"]
    trend: float = field_def["trend_direction"]

    # Linear trend over 90 days
    trended_ec = base_ec + (trend * day_offset)

    # Seasonal variation
    seasonal = _seasonal_multiplier(dt)

    # Intrusion spike (if any)
    intrusion = _intrusion_multiplier(day_offset, field_def)

    # Gaussian noise (±5%)
    noise = _RNG.gauss(1.0, 0.03)          # ~3% std dev

    soil_ec = max(0.1, trended_ec * seasonal * intrusion * noise)
    soil_ec = round(soil_ec, 2)

    # Groundwater EC is 1.2–1.8× soil EC (real-world relationship)
    gw_multiplier = _RNG.uniform(1.2, 1.8)
    gw_ec = round(soil_ec * gw_multiplier, 2)

    # pH: slightly alkaline, more so at higher salinity
    base_ph = 7.2 + (soil_ec * 0.04)
    ph = round(min(9.5, base_ph + _RNG.gauss(0, 0.15)), 1)

    # TDS ≈ EC × 640 ppm (rough conversion for mixed salts)
    tds_ppm = round(soil_ec * 640 * _RNG.uniform(0.95, 1.05))

    # Groundwater depth (shallower near coast / in monsoon months)
    base_depth = 3.5 if field_def["is_coastal"] else 6.0
    seasonal_depth = base_depth * (1.0 - 0.2 * math.sin((dt.month - 7) * math.pi / 6))
    depth_m = round(max(0.5, seasonal_depth + _RNG.gauss(0, 0.3)), 1)

    # Soil temperature
    base_temp = 28.0 + 8.0 * math.sin((dt.month - 1) * math.pi / 6)  # 20–36°C seasonal
    temperature_c = round(base_temp + _RNG.gauss(0, 1.0), 1)

    # Build a deterministic _id from field + timestamp
    ts_str = dt.strftime("%Y%m%dT%H%M")
    reading_id = f"reading-{field_def['_id'].replace('field-', '')}-{ts_str}"

    return {
        "_id": reading_id,
        "field_id": field_def["_id"],
        "timestamp": dt.isoformat(),
        "is_simulated": True,
        "soil_ec_ds_m": soil_ec,
        "groundwater_ec_ds_m": gw_ec,
        "ph": ph,
        "tds_ppm": tds_ppm,
        "depth_m": depth_m,
        "temperature_c": temperature_c,
    }


# ── Public API ────────────────────────────────────────────────────────────────

def get_field_definition(field_id: str) -> dict | None:
    """Return the demo field definition dict for a given field_id."""
    for f in DEMO_FIELDS:
        if f["_id"] == field_id:
            return f
    return None


def get_readings_for_field(
    field_id: str,
    days: int = 90,
    interval_hours: int = 4,
    end_dt: datetime | None = None,
) -> list[dict]:
    """
    Generate a list of simulated sensor readings for one field.

    Parameters
    ----------
    field_id       : e.g. "field-bhav-001"
    days           : How many days of history to generate (default: 90)
    interval_hours : Hours between readings (default: 4 → 6 readings/day)
    end_dt         : End of the window; defaults to now UTC.

    Returns
    -------
    List of reading dicts, oldest first.
    """
    field_def = get_field_definition(field_id)
    if field_def is None:
        logger.error("Unknown demo field_id: %s", field_id)
        return []

    if end_dt is None:
        end_dt = datetime.now(tz=timezone.utc).replace(
            minute=0, second=0, microsecond=0
        )

    start_dt = end_dt - timedelta(days=days)
    readings: list[dict] = []

    current = start_dt
    while current <= end_dt:
        day_offset = (current - start_dt).days
        readings.append(_generate_reading(field_def, current, day_offset))
        current += timedelta(hours=interval_hours)

    return readings


def get_latest_reading(field_id: str) -> dict | None:
    """Return the single most recent simulated reading for a field."""
    readings = get_readings_for_field(field_id, days=1, interval_hours=4)
    return readings[-1] if readings else None


def get_all_fields_latest_readings() -> dict[str, dict]:
    """
    Return a mapping of field_id → latest reading for all 9 demo fields.
    Used by the orchestrator to trigger the agent pipeline at startup.
    """
    return {
        f["_id"]: get_latest_reading(f["_id"])
        for f in DEMO_FIELDS
        if get_latest_reading(f["_id"]) is not None
    }


# ── Cloudant seeding ──────────────────────────────────────────────────────────

def seed_all_demo_data(db_client: Any, days: int = 90) -> None:
    """
    Seed Cloudant (or the in-memory store) with:
      - All 9 field documents
      - All 3 farmer documents
      - All sensor readings (days × 6 readings per field)

    Skips documents that already exist (idempotent).
    Call this once at application startup.
    """
    try:
        from config import settings
    except ImportError:
        import sys
        import os
        sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
        from config import settings

    logger.info("Starting demo data seeding...")

    # Seed fields
    for field_def in DEMO_FIELDS:
        # Exclude simulation-only keys before storing
        field_doc = {k: v for k, v in field_def.items()
                     if k not in ("base_ec", "scenario", "trend_direction", "intrusion_events")}
        db_client.seed_document(settings.DB_FIELDS, field_doc)

    # Seed farmers
    for farmer in DEMO_FARMERS:
        db_client.seed_document(settings.DB_FARMERS, farmer)

    # Seed sensor readings for each field
    total_readings = 0
    for field_def in DEMO_FIELDS:
        readings = get_readings_for_field(field_def["_id"], days=days)
        for reading in readings:
            db_client.seed_document(settings.DB_SENSOR_READINGS, reading)
        total_readings += len(readings)
        logger.info(
            "Seeded %d readings for %s", len(readings), field_def["_id"]
        )

    logger.info(
        "Demo data seeding complete: %d fields, %d farmers, %d sensor readings.",
        len(DEMO_FIELDS),
        len(DEMO_FARMERS),
        total_readings,
    )
