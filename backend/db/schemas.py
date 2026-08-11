"""
backend/db/schemas.py
----------------------
Pydantic v2 models for all data objects flowing through the system.

These models serve three purposes:
  1. API request/response validation (FastAPI)
  2. Cloudant document serialisation (dict())
  3. Type hints for agent inputs/outputs

Naming convention: models use PascalCase; Cloudant field names use snake_case.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


# ── Enumerations ──────────────────────────────────────────────────────────────

class SalinityClass(str, Enum):
    NEGLIGIBLE = "Negligible"
    MILD = "Mild"
    MODERATE = "Moderate"
    HIGH = "High"
    VERY_HIGH = "Very High"


class SalinityTrend(str, Enum):
    RISING = "rising"
    STABLE = "stable"
    FALLING = "falling"


class AlertLevel(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class Season(str, Enum):
    KHARIF = "Kharif"   # June – October (rainy season)
    RABI = "Rabi"       # November – March (winter / cool season)
    ZAID = "Zaid"       # April – June (summer / short season)


# ── Field / Farm ──────────────────────────────────────────────────────────────

class GeoJSONPolygon(BaseModel):
    """Minimal GeoJSON Polygon geometry."""
    type: str = "Polygon"
    coordinates: list[list[list[float]]]  # [[[lon, lat], ...]]


class Field(BaseModel):
    """A single agricultural field / farm block."""
    id: str = Field(alias="_id")
    name: str
    district: str
    block: str
    lat: float
    lon: float
    area_ha: float
    farmer_id: str
    soil_type: str
    is_coastal: bool = False
    geojson_polygon: Optional[GeoJSONPolygon] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}


# ── Sensor Reading ─────────────────────────────────────────────────────────────

class SensorReading(BaseModel):
    """
    A single sensor measurement for one field at one point in time.
    All MVP readings have is_simulated=True.
    """
    id: str = Field(alias="_id")
    field_id: str
    timestamp: datetime
    is_simulated: bool = True
    soil_ec_ds_m: float          # Electrical conductivity of soil, dS/m
    groundwater_ec_ds_m: float   # Electrical conductivity of groundwater, dS/m
    ph: float                    # Soil pH
    tds_ppm: float               # Total Dissolved Salts, ppm
    depth_m: float               # Groundwater depth, metres below surface
    temperature_c: float         # Soil temperature at measurement depth, °C

    model_config = {"populate_by_name": True}

    @field_validator("soil_ec_ds_m", "groundwater_ec_ds_m")
    @classmethod
    def ec_must_be_positive(cls, v: float) -> float:
        if v < 0:
            raise ValueError("EC value must be non-negative")
        return round(v, 2)

    @field_validator("ph")
    @classmethod
    def ph_in_range(cls, v: float) -> float:
        if not (0.0 <= v <= 14.0):
            raise ValueError("pH must be between 0 and 14")
        return round(v, 1)


# ── Salinity Report (Agent 1 output) ─────────────────────────────────────────

class SalinityReport(BaseModel):
    """Output of Agent 1 — Salinity Monitoring Agent."""
    id: str = Field(alias="_id")
    field_id: str
    timestamp: datetime
    salinity_class: SalinityClass
    ec_value: float                  # The EC reading that triggered this report
    groundwater_ec: float
    trend: SalinityTrend
    intrusion_flag: bool = False     # True if seawater intrusion detected
    health_score: int                # 0–100
    llm_summary: str                 # Granite-generated text
    llm_fallback: bool = False       # True if LLM was unavailable
    agent_version: str = "1.0"

    model_config = {"populate_by_name": True}


# ── Crop Recommendation (Agent 2 output) ──────────────────────────────────────

class CropEntry(BaseModel):
    """A single crop recommendation entry."""
    name: str
    ec_tolerance_range: str          # e.g. "6–10 dS/m"
    ec_optimal: float
    season: str
    market_value: str                # "Low" | "Medium" | "High"
    water_efficiency_score: int      # 1–10
    composite_score: float           # Computed ranking score
    notes: str


class CropRecommendation(BaseModel):
    """Output of Agent 2 — Crop Advisory Agent."""
    id: str = Field(alias="_id")
    field_id: str
    report_id: str
    timestamp: datetime
    top_crops: list[CropEntry]
    llm_advisory: str
    llm_fallback: bool = False

    model_config = {"populate_by_name": True}


# ── Reclamation Step ──────────────────────────────────────────────────────────

class ReclamationStep(BaseModel):
    year: int
    action: str
    cost_inr: int
    notes: str = ""


# ── Irrigation & Reclamation Plan (Agent 3 output) ────────────────────────────

class IrrigationReclamationPlan(BaseModel):
    """Output of Agent 3 — Irrigation & Land Reclamation Planning Agent."""
    id: str = Field(alias="_id")
    field_id: str
    timestamp: datetime
    irrigation_method: str
    irrigation_notes: str
    leaching_fraction_pct: float     # % extra water needed to leach salts
    reclamation_steps: list[ReclamationStep]
    total_cost_inr: int
    timeline_months: int
    llm_action_plan: str
    llm_fallback: bool = False

    model_config = {"populate_by_name": True}


# ── Alert Record (Agent 4 output) ─────────────────────────────────────────────

class AlertRecord(BaseModel):
    """Output of Agent 4 — Farmer Alert & Advisory Agent."""
    id: str = Field(alias="_id")
    field_id: str
    timestamp: datetime
    alert_level: AlertLevel
    trigger: str                     # Human-readable trigger description
    message_en: str
    message_gu: str                  # Gujarati
    message_hi: str                  # Hindi
    notified: bool = False
    ack_timestamp: Optional[datetime] = None
    llm_fallback: bool = False

    model_config = {"populate_by_name": True}


# ── Dashboard Payload (Agent 5 output) ────────────────────────────────────────

class TrendPoint(BaseModel):
    """A single data point for the salinity trend sparkline."""
    timestamp: datetime
    ec_value: float


class DistrictSummary(BaseModel):
    district: str
    field_count: int
    avg_ec: float
    health_score: int
    salinity_class: SalinityClass
    critical_alerts: int
    warning_alerts: int
    info_alerts: int


class AgentRunStatus(BaseModel):
    agent_id: int
    agent_name: str
    last_run: Optional[datetime]
    status: str                      # "ok" | "fallback" | "error" | "never"


class FieldDashboardEntry(BaseModel):
    """Full per-field data bundle served to the frontend."""
    field: Field
    latest_reading: Optional[SensorReading]
    salinity_report: Optional[SalinityReport]
    crop_recommendation: Optional[CropRecommendation]
    irrigation_plan: Optional[IrrigationReclamationPlan]
    latest_alert: Optional[AlertRecord]
    trend_sparkline: list[TrendPoint]
    geojson_feature: dict[str, Any]  # GeoJSON Feature with salinity properties


class DashboardPayload(BaseModel):
    """Root payload returned by Agent 5 and the /api/dashboard endpoint."""
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    is_demo_data: bool = True
    district_summaries: list[DistrictSummary]
    fields: list[FieldDashboardEntry]
    llm_executive_summary: str
    llm_fallback: bool = False
    agent_statuses: list[AgentRunStatus]


# ── Farmer ────────────────────────────────────────────────────────────────────

class Farmer(BaseModel):
    id: str = Field(alias="_id")
    name: str
    phone: str
    district: str
    field_ids: list[str]
    language_pref: str = "en"        # "en" | "gu" | "hi"
    alert_channels: list[str] = Field(default_factory=lambda: ["app"])

    model_config = {"populate_by_name": True}


# ── API request/response wrappers ─────────────────────────────────────────────

class AgentRunRequest(BaseModel):
    field_id: str
    trigger: str = "manual"


class AgentRunResponse(BaseModel):
    field_id: str
    trigger: str
    started_at: datetime
    completed_at: datetime
    duration_seconds: float
    dashboard_entry: FieldDashboardEntry


class AlertAckResponse(BaseModel):
    alert_id: str
    ack_timestamp: datetime
    message: str = "Alert acknowledged."


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str
    demo_mode: bool
    ibm_configured: bool
    cloudant_configured: bool
