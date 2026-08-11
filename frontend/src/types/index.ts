// src/types/index.ts
// TypeScript interfaces matching backend Pydantic schemas exactly.

export type SalinityClass = 'Negligible' | 'Mild' | 'Moderate' | 'High' | 'Very High'
export type SalinityTrend  = 'rising' | 'stable' | 'falling'
export type AlertLevel     = 'INFO' | 'WARNING' | 'CRITICAL'
export type Season         = 'Kharif' | 'Rabi' | 'Zaid'

// ── Sensor reading ─────────────────────────────────────────────────────────
export interface SensorReading {
  _id: string
  field_id: string
  timestamp: string
  is_simulated: boolean
  soil_ec_ds_m: number
  groundwater_ec_ds_m: number
  ph: number
  tds_ppm: number
  depth_m: number
  temperature_c: number
}

// ── Field ──────────────────────────────────────────────────────────────────
export interface Field {
  _id: string
  name: string
  district: string
  block: string
  lat: number
  lon: number
  area_ha: number
  farmer_id: string
  soil_type: string
  is_coastal: boolean
  base_ec_demo?: number
  scenario?: string
  geojson_polygon?: GeoJSONGeometry | null
  is_simulated?: boolean
}

export interface GeoJSONGeometry {
  type: string
  coordinates: number[][][]
}

// ── Salinity report (Agent 1) ──────────────────────────────────────────────
export interface SalinityReport {
  _id: string
  field_id: string
  timestamp: string
  salinity_class: SalinityClass
  ec_value: number
  groundwater_ec: number
  trend: SalinityTrend
  intrusion_flag: boolean
  health_score: number
  llm_summary: string
  llm_fallback: boolean
  agent_version: string
  error?: string
  fallback?: boolean
}

// ── Crop recommendation (Agent 2) ─────────────────────────────────────────
export interface CropEntry {
  name: string
  ec_tolerance_range: string
  ec_optimal: number
  season: string
  market_value: string
  water_efficiency_score: number
  composite_score: number
  notes: string
}

export interface CropRecommendation {
  _id: string
  field_id: string
  report_id: string
  timestamp: string
  season: string
  top_crops: CropEntry[]
  llm_advisory: string
  llm_fallback: boolean
  error?: string
}

// ── Irrigation plan (Agent 3) ─────────────────────────────────────────────
export interface ReclamationStep {
  year: number
  action: string
  cost_inr: number
  notes: string
}

export interface IrrigationPlan {
  _id: string
  field_id: string
  timestamp: string
  irrigation_method: string
  irrigation_notes: string
  leaching_fraction_pct: number
  reclamation_steps: ReclamationStep[]
  total_cost_inr: number
  timeline_months: number
  llm_action_plan: string
  llm_fallback: boolean
  error?: string
}

// ── Alert record (Agent 4) ────────────────────────────────────────────────
export interface AlertRecord {
  _id: string
  field_id: string
  timestamp: string
  alert_level: AlertLevel | null
  trigger: string
  message_en: string
  message_gu: string
  message_hi: string
  notified: boolean
  ack_timestamp: string | null
  llm_fallback: boolean
  suppressed?: boolean
  error?: string
}

// ── Dashboard (Agent 5) ───────────────────────────────────────────────────
export interface TrendPoint {
  timestamp: string
  ec_value: number
}

export interface AgentStatus {
  agent_id: number
  agent_name: string
  last_run: string | null
  status: 'ok' | 'error' | 'never' | 'fallback'
}

export interface FieldDashboardEntry {
  field_id: string
  field_name: string
  district: string
  health_score: number
  salinity_class: SalinityClass
  ec_value: number
  trend: SalinityTrend
  intrusion_flag: boolean
  alert_level: AlertLevel | null
  llm_executive_summary: string
  llm_fallback: boolean
  trend_sparkline: TrendPoint[]
  geojson_feature: GeoJSONFeature
  salinity_report: SalinityReport
  crop_recommendation: CropRecommendation
  irrigation_plan: IrrigationPlan
  alert_record: AlertRecord
  agent_statuses?: AgentStatus[]
  generated_at: string
  is_simulated: boolean
  error?: string
}

export interface GeoJSONFeature {
  type: 'Feature'
  properties: {
    field_id: string
    name: string
    district: string
    salinity_class: SalinityClass
    ec_value: number
    health_score: number
    fill_colour: string
    alert_level: AlertLevel | null
    trend: SalinityTrend
    intrusion_flag: boolean
    is_simulated: boolean
  }
  geometry: GeoJSONGeometry | null
}

export interface DistrictSummary {
  district: string
  field_count: number
  avg_ec: number
  health_score: number
  salinity_class: SalinityClass
  critical_alerts: number
  warning_alerts: number
}

export interface DashboardPayload {
  generated_at: string
  is_demo_data: boolean
  district_summaries: DistrictSummary[]
  fields: FieldDashboardEntry[]
}

// ── Farmer ────────────────────────────────────────────────────────────────
export interface Farmer {
  _id: string
  name: string
  phone: string
  district: string
  field_ids: string[]
  language_pref: string
  alert_channels: string[]
}

// ── Crop knowledge base entry (from /api/crops) ───────────────────────────
export interface CropKBEntry {
  id: string
  name: string
  local_names: { gu: string; hi: string }
  ec_tolerance_min: number
  ec_tolerance_max: number
  ec_optimal: number
  seasons: Season[]
  district_suitability: string[]
  market_value_score: number
  water_efficiency: number
  yield_potential_t_ha: number
  notes: string
}

// ── Agent run request/response ────────────────────────────────────────────
export interface AgentRunRequest {
  field_id: string
  trigger?: string
}

export interface AgentRunResponse {
  field_id: string
  trigger: string
  started_at: string
  completed_at: string
  duration_seconds: number
  dashboard_entry: FieldDashboardEntry
  salinity_report: SalinityReport
  crop_recommendation: CropRecommendation
  irrigation_plan: IrrigationPlan
  alert_record: AlertRecord
}

// ── Alerts list ───────────────────────────────────────────────────────────
export interface AlertsListResponse {
  count: number
  alerts: AlertRecord[]
}

// ── Sensor readings response ──────────────────────────────────────────────
export interface SensorReadingsResponse {
  field_id: string
  days: number
  count: number
  is_simulated: boolean
  readings: SensorReading[]
}

// ── Health check ──────────────────────────────────────────────────────────
export interface HealthResponse {
  status: string
  version: string
  demo_mode: boolean
  ibm_configured: boolean
  cloudant_configured: boolean
  cloudant_available: boolean
}
