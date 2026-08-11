# Smart Salinity Ingress & Coastal Farmland Protection Advisor
## Complete Technical Architecture & Implementation Plan
### Gujarat Hackathon 2026 — Challenge 1

---

## Top-Level Overview

An Agentic AI system that monitors soil/groundwater salinity in Gujarat's coastal districts (Bhavnagar, Jamnagar, Kutch), recommends salt-tolerant crops, guides irrigation and land reclamation, sends farmer alerts, and displays a coastal farmland health dashboard. Five specialized AI agents — each powered by IBM Granite LLM via watsonx.ai — collaborate through an orchestrator pattern with a shared state store. The MVP uses simulated/demo sensor data (clearly labelled) but is architected for real IoT sensor integration in the future.

**Design principles:** Minimal complexity, strong hackathon demo, explainable AI, IBM Cloud-native, visually impressive dashboard.

---

## 1. Overall System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        FRONTEND (React + Vite)                              │
│  Dashboard │ Field Map │ Crop Advisor │ Alerts │ Farmer Profile              │
└──────────────────────┬──────────────────────────────────────────────────────┘
                       │ REST API (JSON)
┌──────────────────────▼──────────────────────────────────────────────────────┐
│                   BACKEND — FastAPI (Python)                                │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    AGENT ORCHESTRATOR                               │   │
│  │         (routes requests → agents → collects results)              │   │
│  └──┬──────────┬──────────┬──────────┬─────────────────┬──────────────┘   │
│     │          │          │          │                 │                   │
│  ┌──▼──┐  ┌───▼──┐  ┌────▼──┐  ┌───▼──┐         ┌───▼──────────┐        │
│  │Agent│  │Agent │  │Agent  │  │Agent │         │Agent 5       │        │
│  │ 1   │  │ 2    │  │ 3     │  │ 4    │         │Dashboard     │        │
│  │Soil │  │Crop  │  │Irrig/ │  │Alert │         │Health Agent  │        │
│  │Mon. │  │Advis.│  │Reclam.│  │&Adv. │         │              │        │
│  └──┬──┘  └───┬──┘  └────┬──┘  └───┬──┘         └───┬──────────┘        │
│     └─────────┴──────────┴─────────┴─────────────────┘                   │
│                          │ shared state                                    │
│                   ┌──────▼──────┐                                         │
│                   │ SHARED STATE│  (in-memory dict + Cloudant sync)       │
│                   └─────────────┘                                         │
│                                                                             │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │              IBM GRANITE LLM GATEWAY                                │  │
│  │     (watsonx.ai REST — ibm/granite-13b-instruct-v2)                │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────────────────────┘
                         │
         ┌───────────────┼───────────────┐
         │               │               │
   ┌─────▼──────┐ ┌──────▼──────┐ ┌─────▼──────┐
   │IBM Cloudant│ │IBM Cloud COS│ │Simulated   │
   │(NoSQL DB)  │ │(File Store) │ │Sensor Data │
   └────────────┘ └─────────────┘ └────────────┘
```

**Deployment:** All backend + frontend containerised and deployed on **IBM Cloud Code Engine**.

---

## 2. Agent Responsibilities

### Agent 1 — Soil & Groundwater Salinity Monitoring Agent
- Ingests soil EC (dS/m), groundwater EC, pH, TDS readings from demo data (or future IoT sensors)
- Classifies salinity level: Negligible / Mild / Moderate / High / Very High
- Computes salinity trend (rising / stable / falling) using time-series window
- Detects seawater intrusion events (sudden EC spike near coastal fields)
- Produces a `SalinityReport` object consumed by all other agents
- Calls Granite LLM to generate a natural-language salinity summary for farmers

### Agent 2 — Salinity-Resistant Crop Advisory Agent
- Receives `SalinityReport` from Agent 1
- Queries the crop knowledge base (static JSON/DB) filtered by EC tolerance range
- Ranks crops by: EC tolerance match, market value, seasonal suitability, district context
- Calls Granite LLM to generate advisory text explaining crop choices in farmer-friendly language
- Produces a `CropRecommendation` object with top-5 crops and planting guidance

### Agent 3 — Irrigation & Land Reclamation Planning Agent
- Receives `SalinityReport` + `CropRecommendation`
- Selects irrigation method based on salinity level and recommended crop
- Builds a multi-year land reclamation plan (gypsum dosage, leaching schedule, drainage)
- Estimates cost per hectare for each reclamation practice
- Calls Granite LLM to produce a step-by-step reclamation action plan narrative
- Produces an `IrrigationReclamationPlan` object

### Agent 4 — Farmer Alert & Advisory Agent
- Monitors `SalinityReport` for threshold breaches
- Generates tiered alerts: INFO / WARNING / CRITICAL
- Triggers push notifications / SMS stubs (simulated in MVP)
- Calls Granite LLM to convert technical data into plain Gujarati/Hindi/English advisory messages
- Logs all alerts to Cloudant with timestamps
- Produces an `AlertRecord` object

### Agent 5 — Coastal Farmland Health Dashboard Agent
- Aggregates outputs of Agents 1–4 into a single `DashboardPayload`
- Computes district-level health scores (0–100) per field
- Generates GeoJSON for map overlay (field polygons coloured by salinity level)
- Maintains historical trend data for sparkline charts
- Calls Granite LLM to produce an executive summary paragraph for dashboard header
- Serves the compiled payload to the frontend via REST

---

## 3. Agent Communication Architecture

**Pattern: Orchestrator + Shared State**

```
Request (field_id, trigger) 
        │
        ▼
  ORCHESTRATOR
        │
        ├─ Step 1 → Agent 1 (Salinity Monitor)
        │            └─ writes: shared_state["salinity_report"]
        │
        ├─ Step 2 → Agent 2 (Crop Advisor)       [reads salinity_report]
        │            └─ writes: shared_state["crop_recommendation"]
        │
        ├─ Step 3 → Agent 3 (Irrigation/Reclam)  [reads both above]
        │            └─ writes: shared_state["irrigation_plan"]
        │
        ├─ Step 4 → Agent 4 (Alert)              [reads salinity_report]
        │            └─ writes: shared_state["alert_record"]
        │
        └─ Step 5 → Agent 5 (Dashboard)          [reads ALL above]
                     └─ returns: DashboardPayload to API
```

Each agent is a Python class with a `.run(shared_state: dict) -> dict` method. The orchestrator calls them in dependency order and accumulates results in shared state. Agents do NOT call each other directly — all communication is through the shared state dict, which is persisted to Cloudant at the end of each orchestration cycle.

---

## 4. Data Flow Between Agents

```
[Simulated Sensor / API Input]
  field_id, district, lat/lon, timestamp,
  soil_ec (dS/m), gw_ec (dS/m), ph, tds_ppm, depth_m
          │
          ▼
    Agent 1 OUTPUT → SalinityReport {
      field_id, salinity_class, ec_value,
      trend, intrusion_flag,
      llm_summary (Granite text)
    }
          │
          ▼
    Agent 2 OUTPUT → CropRecommendation {
      field_id, top_crops[{name, ec_tolerance, season, notes}],
      llm_advisory (Granite text)
    }
          │
          ▼
    Agent 3 OUTPUT → IrrigationReclamationPlan {
      irrigation_method, reclamation_steps[],
      cost_estimate_inr, timeline_months,
      llm_action_plan (Granite text)
    }
          │
          ▼
    Agent 4 OUTPUT → AlertRecord {
      alert_level (INFO/WARNING/CRITICAL),
      message_en, message_gu, message_hi,
      timestamp, notified (bool)
    }
          │
          ▼
    Agent 5 OUTPUT → DashboardPayload {
      health_score (0–100),
      geojson_feature,
      trend_sparkline[],
      llm_executive_summary,
      agents_1_4_outputs bundled
    }
```


---

## 5. Frontend Architecture

**Technology:** React 18 + Vite + TypeScript + Tailwind CSS + shadcn/ui

**Key Pages / Views:**

| Route | Component | Purpose |
|---|---|---|
| `/` | `Dashboard.tsx` | Main health overview, district map, summary cards |
| `/field/:id` | `FieldDetail.tsx` | Per-field salinity, crop recommendations, action plan |
| `/alerts` | `AlertCenter.tsx` | Alert feed, history, filter by severity |
| `/crops` | `CropAdvisor.tsx` | Browse recommended crops, filter by EC/season |
| `/reclamation` | `ReclamationPlan.tsx` | Multi-year reclamation schedule, cost breakdown |
| `/settings` | `Settings.tsx` | Demo data controls, farmer profile, language |

**Key Frontend Libraries:**
- **Leaflet.js + react-leaflet** — interactive map with field polygon overlays
- **Recharts** — salinity trend sparklines, bar charts for crop comparison
- **react-i18next** — English / Gujarati / Hindi language switching
- **Axios** — REST API calls to FastAPI backend
- **TanStack Query (React Query)** — caching, loading states, auto-refresh

**Map Strategy:**
- OpenStreetMap base tiles (free, no API key required)
- GeoJSON polygons per field, colour-coded by salinity class:
  - 🟢 Green: Negligible (EC < 2)
  - 🟡 Yellow: Mild (2–4)
  - 🟠 Orange: Moderate (4–8)
  - 🔴 Red: High (8–16)
  - ⚫ Black: Very High (> 16)
- Clicking a polygon opens a detail panel with Granite LLM summary

**Component Hierarchy:**
```
App
├── Layout (Navbar, Sidebar, Footer)
├── Dashboard
│   ├── DistrictMap (Leaflet)
│   ├── SalinityScoreCards (3 districts)
│   ├── TrendChart (Recharts line chart)
│   ├── AgentStatusPanel (which agents ran, when)
│   └── AIExecutiveSummary (Granite LLM output)
├── FieldDetail
│   ├── SalinityGauge
│   ├── CropRecommendationCards
│   ├── IrrigationTimeline
│   └── ReclamationCostTable
└── AlertCenter
    ├── AlertBanner
    └── AlertHistory
```

---

## 6. Backend Architecture

**Technology:** Python 3.11 + FastAPI + Uvicorn

**Module Structure:**
```
backend/
├── main.py              — FastAPI app, CORS, route registration
├── orchestrator.py      — Agent orchestration logic
├── agents/
│   ├── base_agent.py    — Abstract Agent class with .run() interface
│   ├── salinity_monitor.py   — Agent 1
│   ├── crop_advisor.py       — Agent 2
│   ├── irrigation_planner.py — Agent 3
│   ├── alert_agent.py        — Agent 4
│   └── dashboard_agent.py    — Agent 5
├── llm/
│   └── granite_client.py    — Watsonx.ai REST wrapper
├── data/
│   ├── demo_sensor_data.py  — Simulated sensor readings generator
│   ├── crop_knowledge_base.json — Static crop EC data
│   └── district_geodata.json    — GeoJSON for Bhavnagar/Jamnagar/Kutch
├── db/
│   ├── cloudant_client.py   — IBM Cloudant read/write helpers
│   └── schemas.py           — Pydantic models for all data objects
├── api/
│   ├── routes_fields.py     — /api/fields endpoints
│   ├── routes_agents.py     — /api/agents/run endpoint
│   ├── routes_alerts.py     — /api/alerts endpoints
│   └── routes_dashboard.py  — /api/dashboard endpoint
└── config.py               — Environment config, IBM credentials
```

**Key API Endpoints (summary; full list in Section 10):**
- `POST /api/agents/run` — triggers full 5-agent pipeline for a field
- `GET /api/dashboard` — returns compiled DashboardPayload
- `GET /api/fields` — list all demo fields
- `GET /api/alerts` — list alerts with optional severity filter

**Background Tasks:**
- A FastAPI `BackgroundTask` runs the agent pipeline every 15 minutes for each demo field (simulating real-time monitoring)
- Results are cached in Cloudant; frontend polls `/api/dashboard` with a 30s interval

---

## 7. Database Design

**Database:** IBM Cloudant (NoSQL, JSON documents)

**Collections (Cloudant "databases"):**

### fields
```json
{
  "_id": "field-bhav-001",
  "name": "Mahuva Farm Block A",
  "district": "Bhavnagar",
  "block": "Mahuva",
  "lat": 20.7941,
  "lon": 72.0958,
  "area_ha": 2.5,
  "farmer_id": "farmer-001",
  "soil_type": "Coastal Alluvial",
  "geojson_polygon": { ... },
  "created_at": "2024-01-01T00:00:00Z"
}
```

### sensor_readings
```json
{
  "_id": "reading-bhav-001-20240115T1030",
  "field_id": "field-bhav-001",
  "timestamp": "2024-01-15T10:30:00Z",
  "is_simulated": true,
  "soil_ec_ds_m": 6.4,
  "groundwater_ec_ds_m": 8.1,
  "ph": 7.8,
  "tds_ppm": 4096,
  "depth_m": 1.2,
  "temperature_c": 28.5
}
```

### salinity_reports
```json
{
  "_id": "report-bhav-001-20240115T1030",
  "field_id": "field-bhav-001",
  "timestamp": "2024-01-15T10:30:00Z",
  "salinity_class": "Moderate",
  "ec_value": 6.4,
  "trend": "rising",
  "intrusion_flag": false,
  "health_score": 52,
  "llm_summary": "Your field currently shows moderate salinity...",
  "agent_version": "1.0"
}
```

### crop_recommendations
```json
{
  "_id": "crop-rec-bhav-001-20240115T1030",
  "field_id": "field-bhav-001",
  "report_id": "report-bhav-001-20240115T1030",
  "timestamp": "2024-01-15T10:30:00Z",
  "top_crops": [
    { "name": "Barley", "ec_tolerance": "8–10 dS/m", "season": "Rabi", "market_value": "Medium", "notes": "Most salt-tolerant cereal" },
    { "name": "Cotton", "ec_tolerance": "7.5–9 dS/m", "season": "Kharif", "market_value": "High", "notes": "Gujarat's primary cash crop" },
    { "name": "Bajra", "ec_tolerance": "6–8 dS/m", "season": "Kharif", "market_value": "Medium", "notes": "Drought + salt tolerant" }
  ],
  "llm_advisory": "Based on your field's EC of 6.4 dS/m..."
}
```

### irrigation_plans
```json
{
  "_id": "irr-plan-bhav-001-20240115T1030",
  "field_id": "field-bhav-001",
  "irrigation_method": "Drip Irrigation",
  "reclamation_steps": [
    { "year": 1, "action": "Gypsum application 3 t/ha", "cost_inr": 9000 },
    { "year": 1, "action": "Subsurface drainage installation", "cost_inr": 60000 },
    { "year": 2, "action": "Leaching — 1000 mm excess irrigation", "cost_inr": 25000 },
    { "year": 2, "action": "Green manuring (dhaincha)", "cost_inr": 5000 },
    { "year": 3, "action": "Shift to cotton cultivation", "cost_inr": 15000 }
  ],
  "total_cost_inr": 114000,
  "timeline_months": 36,
  "llm_action_plan": "Your 3-year reclamation plan begins with..."
}
```

### alerts
```json
{
  "_id": "alert-bhav-001-20240115T1030",
  "field_id": "field-bhav-001",
  "timestamp": "2024-01-15T10:30:00Z",
  "alert_level": "WARNING",
  "trigger": "EC threshold breach: 6.4 > 6.0 dS/m",
  "message_en": "Warning: Soil salinity in Mahuva Farm Block A has reached Moderate level...",
  "message_gu": "ચેતવણી: માહુવા ફાર્મ બ્લોક A માં જમીનની ક્ષારતા...",
  "message_hi": "चेतावनी: माहुवा फार्म ब्लॉक A में मृदा लवणता...",
  "notified": false,
  "ack_timestamp": null
}
```

### farmers
```json
{
  "_id": "farmer-001",
  "name": "Rameshbhai Patel",
  "phone": "+91-9876543210",
  "district": "Bhavnagar",
  "field_ids": ["field-bhav-001", "field-bhav-002"],
  "language_pref": "gu",
  "alert_channels": ["sms", "app"]
}
```

**Cloudant Indexes:**
- `fields` → index on `district`
- `sensor_readings` → index on `field_id + timestamp`
- `alerts` → index on `field_id + alert_level + notified`

---

## 8. IBM Granite LLM Integration

**Model:** `ibm/granite-13b-instruct-v2` via IBM watsonx.ai

**Authentication:**
```
IBM Cloud IAM API Key → IAM Token endpoint → Bearer token
Token endpoint: https://iam.cloud.ibm.com/identity/token
Watsonx endpoint: https://us-south.ml.cloud.ibm.com/ml/v1/text/generation?version=2024-01-11
```

**GraniteClient Class (pseudocode):**
```python
class GraniteClient:
    model_id = "ibm/granite-13b-instruct-v2"
    base_url = "https://us-south.ml.cloud.ibm.com"
    
    def generate(self, prompt: str, max_tokens=512, temperature=0.5) -> str:
        # POST to /ml/v1/text/generation
        # Returns results[0].generated_text
```

**Prompt Templates Per Agent:**

Agent 1 — Salinity Summary:
```
You are an agricultural soil expert advising a farmer in Gujarat, India.
Field: {field_name}, District: {district}
Current soil EC: {ec} dS/m — classified as {salinity_class}
Trend: {trend} over past 30 days.
Seawater intrusion detected: {intrusion_flag}

In 3–4 sentences, explain what this means for the farmer in simple, encouraging language.
Mention the main risk and one immediate action they can take.
Add disclaimer: "Please validate with local agricultural extension officer."
```

Agent 2 — Crop Advisory:
```
You are a crop advisory expert for Gujarat coastal agriculture.
Soil EC: {ec} dS/m. District: {district}. Season: {season}.
Top recommended crops: {crop_list}

Explain in 4–5 sentences why these crops are suitable, focusing on the most profitable one.
Include one key cultivation tip for saline conditions.
Add disclaimer: "Crop choices should be verified with ICAR or Krishi Vigyan Kendra."
```

Agent 3 — Reclamation Plan:
```
You are a land reclamation expert for saline soils in Gujarat.
Field EC: {ec} dS/m. Area: {area_ha} hectares.
Reclamation steps: {steps_json}
Total estimated cost: INR {cost}

Summarise the 3-year reclamation plan in plain language for the farmer.
Emphasise the most impactful first step.
Add disclaimer: "Costs are estimates; consult local soil testing laboratory."
```

Agent 4 — Farmer Alert:
```
You are a farmer advisory system sending an alert.
Alert level: {alert_level}
Technical data: EC={ec} dS/m, threshold breached: {threshold}
Field: {field_name}, District: {district}

Write a short, clear alert message (max 60 words) for a farmer.
Use simple language. Include: what happened, severity, and one action step.
Generate in English first, then in Gujarati, then in Hindi.
Format: EN: ... | GU: ... | HI: ...
```

Agent 5 — Executive Summary:
```
You are an expert advisor producing an executive summary for a coastal farmland health dashboard.
District: {district}
Fields analysed: {field_count}
Average EC: {avg_ec} dS/m
Alert counts: Critical={critical}, Warning={warning}, Info={info}
Health score: {health_score}/100

Write a 2-sentence executive summary for a dashboard. Be factual and concise.
Add disclaimer: "Data is AI-generated from simulated sensors. Validate with physical tests."
```

**LLM Response Handling:**
- All Granite outputs are stored alongside structured data in Cloudant documents
- Frontend displays Granite text in dedicated "AI Advisory" cards with a "🤖 AI-generated" badge
- Fallback: if Granite call fails, show pre-written template text (no silent failures)

---

## 9. IBM Cloud Integration

| IBM Cloud Service | Purpose | MVP Tier |
|---|---|---|
| **watsonx.ai** | Granite-13B LLM for all 5 agents | Lite / Trial |
| **IBM Cloudant** | Document database (all collections) | Lite (20 GB) |
| **IBM Cloud Object Storage** | Crop knowledge base JSON, geodata, satellite image stubs | Lite (25 GB) |
| **IBM Cloud Code Engine** | Host backend FastAPI app + frontend React build | Pay-per-use |
| **IBM Cloud IAM** | API key management, service-to-service auth | Included |

**Service Wiring:**
- Backend reads `IBM_API_KEY`, `WATSONX_PROJECT_ID`, `CLOUDANT_URL`, `COS_BUCKET` from environment variables (Code Engine secrets)
- Cloudant SDK: `ibmcloudant` Python library
- COS SDK: `ibm-cos-sdk` Python library
- watsonx.ai: direct REST calls via `requests` (or `ibm-watsonx-ai` SDK)


---

## 10. Required APIs

### Backend API Endpoints

| Method | Path | Request Body / Params | Response | Agent(s) |
|---|---|---|---|---|
| `GET` | `/api/health` | — | `{status: "ok"}` | — |
| `GET` | `/api/fields` | `?district=Bhavnagar` | List of field objects | — |
| `GET` | `/api/fields/{field_id}` | — | Single field object | — |
| `POST` | `/api/agents/run` | `{field_id, trigger}` | Full DashboardPayload | All 5 |
| `GET` | `/api/dashboard` | `?district=all` | Aggregated DashboardPayload | Agent 5 |
| `GET` | `/api/salinity/{field_id}` | `?limit=30` | Last N salinity reports | Agent 1 |
| `GET` | `/api/crops` | `?ec_min=4&ec_max=8&season=Kharif` | Filtered crop list | Agent 2 |
| `GET` | `/api/crops/recommend/{field_id}` | — | Crop recommendation for field | Agent 2 |
| `GET` | `/api/irrigation/{field_id}` | — | Irrigation + reclamation plan | Agent 3 |
| `GET` | `/api/alerts` | `?level=WARNING&field_id=x` | Alert list | Agent 4 |
| `POST` | `/api/alerts/{alert_id}/ack` | — | Updated alert | Agent 4 |
| `GET` | `/api/sensor-readings/{field_id}` | `?hours=24` | Raw sensor readings | — |
| `POST` | `/api/sensor-readings` | `{field_id, ec, ph, ...}` | Created reading | — |
| `GET` | `/api/geodata/{district}` | — | GeoJSON FeatureCollection | Agent 5 |
| `GET` | `/api/farmers/{farmer_id}` | — | Farmer profile | — |

### External APIs Used
| API | Purpose | Auth |
|---|---|---|
| IBM watsonx.ai REST | Granite LLM text generation | IBM IAM Bearer token |
| IBM Cloudant | Document CRUD | API key (Basic auth) |
| IBM Cloud IAM | Token refresh | API key |
| OpenStreetMap Nominatim | Optional geocoding for new fields | None (public) |

---

## 11. Sample / Demo Data

**⚠ IMPORTANT:** All sensor data in the MVP is simulated. Every document in Cloudant includes `"is_simulated": true`. The frontend shows a persistent yellow banner: **"⚠️ DEMO MODE — Sensor data is simulated for demonstration purposes."**

**Demo Field Roster (9 fields across 3 districts):**

| Field ID | Name | District | Block | EC (dS/m) | Scenario |
|---|---|---|---|---|---|
| field-bhav-001 | Mahuva Farm A | Bhavnagar | Mahuva | 6.4 | Moderate — rising trend |
| field-bhav-002 | Sihor Cotton Field | Bhavnagar | Sihor | 3.1 | Mild — stable |
| field-bhav-003 | Bhavnagar Coast A | Bhavnagar | Ghogha | 12.8 | High — intrusion flag |
| field-jamn-001 | Lalpur Groundnut | Jamnagar | Lalpur | 4.7 | Moderate — stable |
| field-jamn-002 | Dwarka Sesame | Jamnagar | Dwarka | 8.9 | High — rising |
| field-jamn-003 | Jamnagar City Farm | Jamnagar | Jamnagar | 2.3 | Mild — falling |
| field-kutch-001 | Banni Forage A | Kutch | Bhuj | 14.6 | High — stable |
| field-kutch-002 | Mundra Coast Field | Kutch | Mundra | 18.3 | Very High — intrusion flag |
| field-kutch-003 | Rann Edge Field | Kutch | Nakhatrana | 9.2 | High — rising |

**Simulated Sensor Data Generation Logic:**
- Each field has a base EC value (from table above)
- Time-series data: 90 days of historical readings at 4-hour intervals
- Seasonal variation applied: ±15% based on month (peak in April–May, trough in September)
- Random noise: ±5% Gaussian per reading
- Intrusion events: sudden +20–40% EC spike for coastal fields when `intrusion_flag=true`
- Groundwater EC is always 1.2–1.8× soil EC (consistent with real-world patterns)

**Demo Farmer Roster:**

| Farmer ID | Name | District | Language |
|---|---|---|---|
| farmer-001 | Rameshbhai Patel | Bhavnagar | Gujarati |
| farmer-002 | Jayaben Desai | Jamnagar | Gujarati |
| farmer-003 | Hussainbhai Sindhi | Kutch | Hindi |

---

## 12. Salinity Monitoring Logic

**Classification thresholds (EC of soil water extract in dS/m):**

| Class | EC Range | Health Score | Colour |
|---|---|---|---|
| Negligible | 0–2.0 | 90–100 | 🟢 Green |
| Mild | 2.0–4.0 | 65–89 | 🟡 Yellow |
| Moderate | 4.0–8.0 | 35–64 | 🟠 Orange |
| High | 8.0–16.0 | 10–34 | 🔴 Red |
| Very High | > 16.0 | 0–9 | ⚫ Black |

**Health Score Formula:**
```
health_score = max(0, 100 - (ec_value × 4.5))
# Capped at 100 for EC ≤ 2; approaches 0 at EC ≈ 22
```

**Trend Detection (30-day window):**
```
avg_ec_last_7d   vs   avg_ec_prev_23d
if (last_7d - prev_23d) / prev_23d > +10%  → trend = "rising"
if (last_7d - prev_23d) / prev_23d < -10%  → trend = "falling"
else                                        → trend = "stable"
```

**Seawater Intrusion Detection:**
```
if field.is_coastal AND
   reading.gw_ec > 8.0 AND
   (reading.gw_ec - avg_ec_30d) / avg_ec_30d > 0.25
then intrusion_flag = True
```
(Distance from coast < 5 km is classified as `is_coastal`)

---

## 13. Crop Recommendation Logic

**Algorithm (deterministic rules + LLM narrative):**

1. Filter `crop_knowledge_base` where `ec_tolerance_min <= field_ec <= ec_tolerance_max`
2. Filter by `season` (Kharif: June–October, Rabi: November–March, Zaid: April–June)
3. Filter by `district_suitability` list containing the field's district
4. Rank by composite score:
   ```
   score = (market_value_score × 0.4) + (ec_fit_score × 0.35) + (water_efficiency × 0.25)
   ```
   where `ec_fit_score = 1 - abs(field_ec - crop_optimal_ec) / crop_ec_range`
5. Return top 5 crops
6. Pass top 5 list to Granite for farmer-friendly narrative

**Crop Knowledge Base Structure (15 crops):**
```json
{
  "name": "Barley",
  "ec_tolerance_min": 6.0,
  "ec_tolerance_max": 10.0,
  "ec_optimal": 7.0,
  "seasons": ["Rabi"],
  "district_suitability": ["Bhavnagar", "Jamnagar", "Kutch"],
  "market_value_score": 6,
  "water_efficiency": 8,
  "notes": "Most salt-tolerant cereal; ideal for saline belt"
}
```

---

## 14. Irrigation Recommendation Logic

**Decision matrix:**

| Salinity Class | Primary Method | Secondary | Notes |
|---|---|---|---|
| Negligible | Any | Drip preferred | Standard farming practices |
| Mild | Drip irrigation | Furrow | Avoid sprinkler (leaf burn risk) |
| Moderate | Drip irrigation | Subsurface drip | Add leaching fraction 15–20% |
| High | Subsurface drip | Furrow with drainage | Mandatory subsurface drainage |
| Very High | Phased leaching only | No production crops | Soil reclamation first |

**Leaching Requirement (LR) Calculation:**
```
LR = EC_irrigation_water / (5 × EC_threshold_crop - EC_irrigation_water)
Example: EC_water=1.5, EC_threshold=6.0 → LR = 1.5/(30-1.5) = 5.3%
```
(Means 5.3% more water than evapotranspiration needed to leach salts)

**Water Quality Check:**
- If `irrigation_water_ec > 2.0 dS/m`: flag "Use blended water or treat before use"
- If `irrigation_water_ec > 4.0 dS/m`: flag "Irrigation water itself is saline — drip only"

---

## 15. Land Reclamation Recommendation Logic

**Rule-based decision tree (then Granite generates narrative):**

```
if salinity_class == "Negligible":   → no reclamation needed
if salinity_class == "Mild":         → mulching + green manure (Year 1 only)
if salinity_class == "Moderate":     → gypsum 3 t/ha + leaching (Year 1–2)
if salinity_class == "High":         → gypsum 5 t/ha + subsurface drainage + leaching (Year 1–3)
if salinity_class == "Very High":    → full reclamation package (Year 1–5)
```

**Full Reclamation Package (Very High):**
1. Year 1: Gypsum 5 t/ha + Install subsurface tile drains at 0.9m depth
2. Year 1–2: Leaching cycles (apply 1200 mm water in 4 applications, drain between each)
3. Year 2: Green manuring with dhaincha (Sesbania bispinosa) — plow in at flowering
4. Year 2–3: Grow salt-tolerant forage crops (barley silage) — rebuild soil organic matter
5. Year 3–4: Compost 8 t/ha + bio-fertiliser inoculation
6. Year 4+: Gradual introduction of target cash crop (cotton/groundnut)

**Cost Estimation:**
- Costs are district-specific (Kutch is higher due to logistics)
- All costs labelled as estimates in the output
- Source: "Based on Gujarat Agriculture Department guidelines (indicative)"

---

## 16. Farmer Alert Logic

**Alert thresholds:**

| Alert Level | Trigger Condition |
|---|---|
| `INFO` | EC crosses into next higher class (e.g., Negligible → Mild) |
| `WARNING` | EC rises 20% in 7 days OR salinity_class = Moderate OR Mild + intrusion_flag |
| `CRITICAL` | EC > 8.0 dS/m OR intrusion_flag AND trend = "rising" OR salinity_class = Very High |

**Alert Generation Rules:**
- Duplicate suppression: Do not re-generate same alert_level for same field within 24 hours
- Escalation: If WARNING persists 48 hours unacknowledged → auto-escalate to CRITICAL
- Recovery alert: If EC drops below previous alert threshold → send INFO "Salinity improving"

**Notification Channels (MVP):**
- In-app alert feed (real)
- SMS stub: logs message to console (marked `[SMS_STUB]`) — real SMS via Twilio/MSG91 in production
- Email stub: same approach

**Multi-language Output:**
- Alert messages generated in EN, GU (Gujarati), HI (Hindi) via Granite LLM
- Language delivered based on `farmer.language_pref`

---

## 17. Dashboard Design

**Layout (1280px wide, responsive):**

```
┌────────────────────────────────────────────────────────────────────────┐
│ 🌊 Smart Salinity Advisor    [Bhavnagar ▾] [Jamnagar ▾] [Kutch ▾]  [⚙] │
│ ⚠️ DEMO MODE — Sensor data is simulated for demonstration purposes       │
├────────────────────┬───────────────────────────────────────────────────┤
│                    │  ┌──────────┐ ┌──────────┐ ┌──────────┐          │
│   INTERACTIVE MAP  │  │Bhavnagar │ │Jamnagar  │ │Kutch     │          │
│   (Leaflet.js)     │  │Health 58 │ │Health 42 │ │Health 28 │          │
│                    │  │🟠 Moderate│ │🔴 High   │ │🔴 High   │          │
│   Field polygons   │  └──────────┘ └──────────┘ └──────────┘          │
│   coloured by EC   │                                                   │
│                    │  SALINITY TREND (30 days) — Recharts Line Chart   │
│   Click → detail   │  [EC dS/m over time for selected district]        │
│   panel opens      │                                                   │
├────────────────────┤───────────────────────────────────────────────────┤
│  AI EXECUTIVE SUMMARY (Granite LLM)                    🤖 AI-generated  │
│  "Coastal fields in Kutch show rising salinity..."                     │
├──────────────────────────────┬─────────────────────────────────────────┤
│ RECENT ALERTS                │ AGENT STATUS                            │
│ 🔴 CRITICAL field-kutch-002  │ ✅ Agent 1 — last run 2 min ago          │
│ 🟡 WARNING  field-jamn-002   │ ✅ Agent 2 — last run 2 min ago          │
│ ℹ️  INFO    field-bhav-001   │ ✅ Agent 3 — last run 2 min ago          │
└──────────────────────────────┴─────────────────────────────────────────┘
```

**Field Detail Panel (right slide-over when map polygon clicked):**
```
┌──────────────────────────────────────────┐
│ Mahuva Farm A — Bhavnagar                │
│ EC: 6.4 dS/m 🟠 Moderate (↑ rising)     │
│ [Salinity Gauge — semicircle chart]      │
├──────────────────────────────────────────┤
│ 🌾 TOP CROPS                             │
│  1. Cotton (EC 7.5–9) — High value       │
│  2. Barley (EC 6–10)  — Safe choice      │
│  3. Bajra  (EC 6–8)   — Drought-tolerant │
├──────────────────────────────────────────┤
│ 💧 IRRIGATION: Drip irrigation           │
│ Leaching fraction: 15%                   │
├──────────────────────────────────────────┤
│ 🏗 RECLAMATION PLAN                      │
│ Year 1: Gypsum 3 t/ha — INR 9,000       │
│ Year 2: Leaching — INR 25,000            │
│ Total: INR 1,14,000 / 3 years            │
├──────────────────────────────────────────┤
│ 🤖 AI ADVISORY (Granite)                 │
│ "Your field currently shows moderate..." │
└──────────────────────────────────────────┘
```

**Colour / Visual Design:**
- Primary: IBM Blue (#0F62FE)
- Warning accents: IBM Yellow (#F1C21B), IBM Red (#DA1E28)
- Background: Dark navy (#001141) for dramatic hackathon appeal
- Font: IBM Plex Sans (IBM's official typeface — free on Google Fonts)
- Icons: Heroicons v2 (MIT license)

---

## 18. User Workflow

```
1. Judge/User opens dashboard
   → Sees Gujarat map with 9 colour-coded field polygons
   → District health score cards show at a glance

2. User clicks a field polygon (e.g. Mundra Coast — Very High)
   → Field detail panel slides open
   → Salinity gauge shows EC 18.3 dS/m in red
   → Granite LLM advisory text explains the risk
   → Top crops listed (limited to halophytes/forage at this EC)
   → 5-year reclamation plan with costs shown

3. User navigates to Alert Center
   → Sees CRITICAL alert for Mundra Coast
   → Alert text shown in English + Gujarati
   → Can acknowledge alert (marks as read)

4. Judge clicks "Run Agents Now" button (manual trigger for demo)
   → All 5 agents execute in sequence
   → Agent status panel shows live progress
   → Results update on map and cards in real-time

5. User switches language to Gujarati
   → UI labels, alerts, and LLM advisory text switch to Gujarati

6. User navigates to Crop Advisor
   → Filter by EC range slider
   → Browse 15 salt-tolerant crops with EC charts

7. User views Reclamation Plan page
   → Full 3–5 year plan for selected field
   → Downloadable PDF (stub in MVP)
```

---

## 19. Security

**Authentication:** IBM Cloud IAM API keys stored in Code Engine environment secrets — never in source code or frontend.

**API Security:**
- Backend: CORS configured to allow only the frontend Code Engine domain
- All `/api/` routes: optional API key header for demo protection (`X-Demo-Key`)
- No user login required in MVP (it's a demo; no PII stored beyond demo farmer records)
- HTTPS enforced by Code Engine (TLS termination at load balancer)

**Data:**
- All sensor readings labelled `is_simulated: true`
- No real farmer PII; demo farmer records use fictional names
- Cloudant access via service credentials with least-privilege (read/write to specific databases only)
- watsonx.ai calls made server-side only; API key never exposed to browser

**Future Production Security:**
- Add IBM App ID for farmer authentication
- Encrypt farmer phone numbers at rest
- Audit log all agent runs and alert generations

---

## 20. Error Handling

**LLM Failures (Granite unavailable):**
- GraniteClient catches HTTP errors and timeouts (30s timeout)
- Fallback: return pre-written template string for that agent
- Error logged to console; `llm_fallback: true` flag added to Cloudant document
- Frontend shows "AI Advisory temporarily unavailable" with grey badge instead of blue

**Database Failures (Cloudant unavailable):**
- All Cloudant writes are attempted; on failure, results stored in local in-memory dict
- Background retry every 60 seconds
- API responses still served from in-memory state

**Agent Pipeline Failures:**
- Each agent wrapped in try/except
- If Agent N fails, orchestrator continues with Agents N+1 using partial state
- Failed agent result replaced with `{"error": "Agent N failed", "fallback": true}`
- Frontend gracefully shows "—" for unavailable data sections

**Demo Data Failures:**
- Demo sensor data generation is pure Python (no external dependency) — cannot fail
- If Cloudant read fails, fall back to demo data generator for UI display

**Frontend:**
- React Error Boundaries on each major section (map, agent status, alerts)
- TanStack Query retry: 2 retries with 3s backoff before showing error state
- Skeleton loading states on all data-dependent components

---

## 21. Testing

**Backend Testing:**
- Framework: **pytest** + **pytest-asyncio**
- Unit tests for each agent's rule-based logic (no LLM calls — mock GraniteClient)
- Integration tests for FastAPI routes (TestClient)
- Test for salinity classification thresholds (boundary values)
- Test for crop recommendation filtering logic
- Test for alert threshold logic and duplicate suppression

**Running a single test:**
```bash
pytest backend/tests/test_salinity_monitor.py::test_classify_moderate -v
```

**Frontend Testing:**
- Framework: **Vitest** + **React Testing Library**
- Unit tests for salinity classification display components
- Test that `is_simulated` banner appears on all data views
- Test language switching (EN → GU → HI)

**Running a single frontend test:**
```bash
cd frontend && npx vitest run src/components/SalinityGauge.test.tsx
```

**Demo Data Validation:**
- Test that all 9 demo fields generate valid sensor readings
- Test that EC values are within expected ranges for each field's scenario
- Test that seasonal variation applies correctly

**Test Coverage Target:** 70% backend rule logic; UI smoke tests only for MVP.

---

## 22. Deployment

**Containerisation:**
```
backend/Dockerfile    — Python 3.11, FastAPI, Uvicorn on port 8000
frontend/Dockerfile   — Node 20 build, Nginx serving on port 80
```

**IBM Cloud Code Engine Deployment:**
```bash
# Backend
ibmcloud ce app create \
  --name salinity-backend \
  --image us.icr.io/salinity/backend:latest \
  --port 8000 \
  --env-from-secret salinity-secrets

# Frontend
ibmcloud ce app create \
  --name salinity-frontend \
  --image us.icr.io/salinity/frontend:latest \
  --port 80 \
  --env REACT_APP_API_URL=https://salinity-backend.codeengine.cloud
```

**Secrets (Code Engine):**
```
IBM_API_KEY=<watsonx api key>
WATSONX_PROJECT_ID=<project id>
CLOUDANT_URL=<cloudant instance url>
CLOUDANT_APIKEY=<cloudant api key>
COS_BUCKET=salinity-assets
COS_ENDPOINT=https://s3.us-south.cloud-object-storage.appdomain.cloud
```

**IBM Container Registry:**
- Images pushed to `us.icr.io/salinity/` namespace
- Namespace created in IBM Cloud Container Registry (Lite tier: 500 MB free)

**CI/CD (optional for hackathon):**
- GitHub Actions workflow: on push to `main` → build images → push to ICR → deploy to Code Engine

---

## 23. Hackathon Demonstration Flow

**Total demo duration: ~8 minutes**

### Minute 1–2: Problem Introduction
- Show Gujarat map slide with salinity hotspots
- Explain the 3 districts: Bhavnagar, Jamnagar, Kutch
- State the problem: seawater intrusion → EC rise → crop loss → farmer poverty

### Minute 2–4: Dashboard Overview
- Open live dashboard showing 9 fields, 3 districts
- Point out colour-coded map: Very High (black) at Mundra Coast in Kutch
- Show district health score cards (Kutch: 28/100 — alarming)
- Scroll to AI Executive Summary by Granite LLM

### Minute 4–6: Field Detail Deep Dive
- Click Mundra Coast field (Very High EC = 18.3 dS/m)
- Walk through: Salinity gauge → Crop Recommendations → Reclamation Plan → AI Advisory
- Click "Run Agents Now" — show live agent pipeline executing
- Agents 1 → 2 → 3 → 4 → 5 complete in ~10 seconds; results update

### Minute 6–7: Farmer Alert
- Navigate to Alert Center
- Show CRITICAL alert in English and Gujarati
- Acknowledge the alert — status updates live
- Show alert history log in Cloudant (optional: show raw JSON in second browser tab)

### Minute 7–8: Future Vision
- Show architecture diagram (Section 1)
- Highlight: "Swap simulated sensor data for real IoT sensors with zero code changes"
- Mention IBM Granite's multilingual capability for Gujarati farmers
- Close with impact statement: 3 districts, 2.3 million farmers, food security

**Judge Q&A Preparation:**
- "Why IBM Granite?" → Low hallucination, Apache 2.0 license, Gujarati support, IBM Cloud integration
- "Is the data real?" → No — clearly labelled as simulated; architecture ready for real sensors
- "How would real sensors connect?" → See Section 24

---

## 24. Future IoT / Sensor Integration

**Current MVP:** Pure simulated data via `demo_sensor_data.py`

**Phase 2 — IoT Integration Architecture:**

```
Real Sensor Hardware:
  ├── Soil EC probes (e.g. Decagon 5EC, Stevens HydraProbe)
  ├── Groundwater level + EC loggers (e.g. In-Situ Aqua TROLL)
  └── Weather station (temperature, humidity, evapotranspiration)
          │
          ▼ MQTT / LoRaWAN
  ┌─────────────────────┐
  │ IoT Gateway          │  (Raspberry Pi / Industrial IoT gateway per village)
  │ (edge processing)    │
  └──────────┬───────────┘
             │ HTTPS / MQTT over TLS
             ▼
  IBM IoT Platform / IBM Event Streams (Kafka)
  Topic: salinity/readings/{field_id}
             │
             ▼ Consumer (FastAPI background task)
  POST /api/sensor-readings
  → Identical flow as simulated data
```

**Code Change Required to Support Real Sensors:**
- Only `demo_sensor_data.py` is replaced with real MQTT consumer
- All agent logic, Cloudant storage, frontend are unchanged
- `is_simulated: false` flag set on real readings

**Connectivity Approach for Rural Gujarat:**
- LoRaWAN for low-power, long-range (5–15 km) sensor-to-gateway
- BSNL/Jio 4G modem on IoT gateway for internet uplink
- Offline buffer: gateway stores readings locally during connectivity loss; syncs when reconnected

**Government Data Integration (Phase 3):**
- Gujarat Agri Dept soil survey data (via data.gov.in APIs)
- India Meteorological Department (IMD) rainfall API
- ISRO Bhuvan satellite imagery API (multispectral soil analysis)

---

## A. Recommended Technology Stack

| Layer | Technology | Justification |
|---|---|---|
| **AI / LLM** | IBM Granite-13B-Instruct-v2 via watsonx.ai | Hackathon requirement; low hallucination; Gujarati support |
| **Agent Framework** | Custom Python orchestrator (no framework overhead) | Simplest for MVP; clear sequential flow; easy to debug in demo |
| **Backend** | Python 3.11 + FastAPI | Fast development; async; excellent IBM SDK support |
| **Database** | IBM Cloudant (NoSQL) | JSON-native; free tier; geospatial indexing; offline sync |
| **File Storage** | IBM Cloud Object Storage | Static knowledge base JSON; image stubs |
| **Hosting** | IBM Cloud Code Engine | Serverless containers; auto-scale; IBM Cloud-native |
| **Frontend** | React 18 + Vite + TypeScript + Tailwind | Fast build; component reuse; professional look |
| **Map** | Leaflet.js + react-leaflet + OpenStreetMap | Free; no API key; offline-capable |
| **Charts** | Recharts | React-native; simple API; good defaults |
| **Container Registry** | IBM Container Registry | Required for Code Engine deployment |

---

## B. Complete Project Folder Structure

```
smart-salinity-advisor/
├── README.md
├── AGENTS.md
├── docker-compose.yml              — Local development (backend + frontend)
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── .env.example
│   ├── main.py
│   ├── config.py
│   ├── orchestrator.py
│   │
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base_agent.py
│   │   ├── salinity_monitor.py
│   │   ├── crop_advisor.py
│   │   ├── irrigation_planner.py
│   │   ├── alert_agent.py
│   │   └── dashboard_agent.py
│   │
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── granite_client.py
│   │   └── prompt_templates.py
│   │
│   ├── data/
│   │   ├── demo_sensor_data.py
│   │   ├── crop_knowledge_base.json
│   │   ├── district_geodata.json
│   │   └── salinity_thresholds.json
│   │
│   ├── db/
│   │   ├── __init__.py
│   │   ├── cloudant_client.py
│   │   └── schemas.py
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes_fields.py
│   │   ├── routes_agents.py
│   │   ├── routes_alerts.py
│   │   ├── routes_sensors.py
│   │   └── routes_dashboard.py
│   │
│   └── tests/
│       ├── conftest.py
│       ├── test_salinity_monitor.py
│       ├── test_crop_advisor.py
│       ├── test_alert_agent.py
│       ├── test_irrigation_planner.py
│       └── test_api_routes.py
│
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── tailwind.config.ts
│   ├── index.html
│   │
│   ├── public/
│   │   └── favicon.svg
│   │
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── router.tsx
│       │
│       ├── components/
│       │   ├── layout/
│       │   │   ├── Navbar.tsx
│       │   │   ├── Sidebar.tsx
│       │   │   └── DemoBanner.tsx        — ⚠️ simulated data notice
│       │   ├── map/
│       │   │   ├── DistrictMap.tsx
│       │   │   ├── FieldPolygon.tsx
│       │   │   └── FieldDetailPanel.tsx
│       │   ├── charts/
│       │   │   ├── SalinityTrendChart.tsx
│       │   │   ├── SalinityGauge.tsx
│       │   │   └── CropComparisonBar.tsx
│       │   ├── alerts/
│       │   │   ├── AlertBanner.tsx
│       │   │   └── AlertCard.tsx
│       │   └── agents/
│       │       └── AgentStatusPanel.tsx
│       │
│       ├── pages/
│       │   ├── Dashboard.tsx
│       │   ├── FieldDetail.tsx
│       │   ├── AlertCenter.tsx
│       │   ├── CropAdvisor.tsx
│       │   ├── ReclamationPlan.tsx
│       │   └── Settings.tsx
│       │
│       ├── api/
│       │   ├── client.ts
│       │   ├── fields.ts
│       │   ├── alerts.ts
│       │   ├── agents.ts
│       │   └── dashboard.ts
│       │
│       ├── types/
│       │   └── index.ts                  — TypeScript interfaces for all data objects
│       │
│       ├── i18n/
│       │   ├── en.json
│       │   ├── gu.json                   — Gujarati translations
│       │   └── hi.json                   — Hindi translations
│       │
│       └── tests/
│           ├── SalinityGauge.test.tsx
│           ├── AlertCard.test.tsx
│           └── DemoBanner.test.tsx
│
├── .github/
│   └── workflows/
│       └── deploy.yml                    — CI/CD: build → push ICR → deploy Code Engine
│
└── docs/
    ├── architecture.png
    ├── api-spec.yaml                     — OpenAPI 3.0 spec
    └── demo-script.md
```

---

## C. Database Schema (Cloudant Collections Summary)

| Collection | Primary Key | Key Fields | Indexes |
|---|---|---|---|
| `fields` | `field-{district}-{n}` | district, lat, lon, area_ha, farmer_id | district |
| `sensor_readings` | `reading-{field_id}-{timestamp}` | field_id, timestamp, soil_ec_ds_m, gw_ec_ds_m, ph, is_simulated | field_id + timestamp |
| `salinity_reports` | `report-{field_id}-{timestamp}` | field_id, salinity_class, ec_value, trend, health_score | field_id + timestamp |
| `crop_recommendations` | `crop-rec-{field_id}-{timestamp}` | field_id, top_crops[], llm_advisory | field_id |
| `irrigation_plans` | `irr-plan-{field_id}-{timestamp}` | field_id, irrigation_method, reclamation_steps[], total_cost_inr | field_id |
| `alerts` | `alert-{field_id}-{timestamp}` | field_id, alert_level, message_en, message_gu, message_hi, notified | field_id + alert_level + notified |
| `farmers` | `farmer-{n}` | name, phone, district, field_ids[], language_pref | district |

---

## D. API List

See Section 10 for full table. Summary count: **15 backend endpoints**, 3 external service APIs.

---

## E. Agent Responsibilities (Summary)

| Agent | Primary Input | Primary Output | Granite Prompt |
|---|---|---|---|
| 1 — Salinity Monitor | sensor_readings | SalinityReport | Salinity summary for farmer |
| 2 — Crop Advisor | SalinityReport | CropRecommendation | Crop choice explanation |
| 3 — Irrigation/Reclamation | SalinityReport + CropRecommendation | IrrigationReclamationPlan | Step-by-step action plan |
| 4 — Alert & Advisory | SalinityReport | AlertRecord (EN + GU + HI) | Multi-language alert message |
| 5 — Dashboard | All above outputs | DashboardPayload | Executive summary |

---

## F. Agent Communication Architecture (Summary)

**Pattern:** Sequential Orchestrator with Shared State Dict

```
Trigger (field_id)
→ Orchestrator
  → Agent 1 → shared_state["salinity_report"]
  → Agent 2 → shared_state["crop_recommendation"]   (reads salinity_report)
  → Agent 3 → shared_state["irrigation_plan"]        (reads salinity_report + crop_recommendation)
  → Agent 4 → shared_state["alert_record"]           (reads salinity_report)
  → Agent 5 → DashboardPayload                       (reads all)
→ Persist full shared_state to Cloudant
→ Return DashboardPayload to API caller
```

No inter-agent direct calls. No message bus in MVP. Communication is strictly through shared_state.

---

## G. Step-by-Step Implementation Roadmap

### Phase 1 — Foundation (Days 1–2)
1. Create GitHub repository, project folder structure
2. Set up IBM Cloud account: activate watsonx.ai, Cloudant, COS, Code Engine
3. Obtain IBM API key and watsonx.ai project ID
4. Build `GraniteClient` and verify Granite-13B text generation with a test prompt
5. Build `CloudantClient` and verify document CRUD
6. Create all Cloudant databases and indexes
7. Write `demo_sensor_data.py` — generate 90-day historical data for 9 fields
8. Seed Cloudant with demo fields, farmers, and sensor readings

### Phase 2 — Backend Agents (Days 3–5)
9. Implement `base_agent.py` abstract class
10. Implement Agent 1 (SalinityMonitor) — classification, trend, intrusion detection
11. Implement Agent 2 (CropAdvisor) — rule-based crop ranking + Granite narrative
12. Implement Agent 3 (IrrigationPlanner) — decision matrix + cost table + Granite plan
13. Implement Agent 4 (AlertAgent) — threshold rules, dedup, multi-language via Granite
14. Implement Agent 5 (DashboardAgent) — aggregation, health score, executive summary
15. Implement `orchestrator.py` — sequential pipeline
16. Implement FastAPI routes and run all endpoints locally
17. Write pytest unit tests for all agent logic

### Phase 3 — Frontend (Days 5–7)
18. Scaffold React + Vite + TypeScript + Tailwind project
19. Add Leaflet.js map with 9 field polygons and colour coding
20. Build Dashboard page with district score cards and trend chart
21. Build FieldDetailPanel (slide-over) with all 5 agent outputs
22. Build AlertCenter page with acknowledge functionality
23. Build AgentStatusPanel with live run trigger button
24. Add react-i18next with EN/GU/HI support
25. Add DemoBanner (persistent ⚠️ simulated data notice)
26. Connect all API calls via TanStack Query
27. Write Vitest smoke tests

### Phase 4 — Integration & Deployment (Day 7–8)
28. Write Dockerfiles for backend and frontend
29. Build images, push to IBM Container Registry
30. Deploy backend to Code Engine with secrets
31. Deploy frontend to Code Engine with API URL env var
32. Test full end-to-end flow on live deployment
33. Record demo video (backup for live demo failure)

### Phase 5 — Polish & Demo Prep (Day 8–9)
34. Refine Granite prompt templates based on output quality
35. Add PDF export stub for reclamation plan
36. Prepare demo script (Section 23)
37. Rehearse live demo with manual "Run Agents Now" trigger

---

## H. Hackathon Demo Scenario

**Title:** "Rameshbhai's Farm in Crisis — How Smart Salinity Advisor Helps"

**Scenario:** Rameshbhai Patel (fictional) farms 2.5 hectares near Mundra, Kutch. He's noticed his crops failing over the past two seasons. He opens Smart Salinity Advisor on his mobile browser.

**Demo Script:**
1. Open dashboard → Kutch district shown in red/black — **dramatic first impression**
2. "Let me show you his field — Mundra Coast, Kutch" → click polygon
3. EC 18.3 dS/m — Very High — "This explains the crop failures"
4. Granite AI Summary: "Your soil has severe salinity. Standard crops cannot grow here."
5. Crop recommendations: Date palm, halophytes, forage crops — "Not what he wanted to grow, but what will actually survive"
6. Reclamation plan: 5-year path back to viable farming — cost shown
7. Switch to Alert Center: CRITICAL alert — "Rameshbhai would have received this on his phone, in Gujarati"
8. Show Gujarati alert text — demonstrate multilingual capability
9. Click "Run Agents Now" — live agent pipeline executes — "All five AI agents working for Rameshbhai in seconds"
10. Close: "With real IoT sensors, this updates automatically every 15 minutes. Today it's demo data — tomorrow, it's Rameshbhai's actual soil."

**Key Judge Takeaways:**
- Five agents with clear distinct responsibilities
- IBM Granite LLM producing real, contextual recommendations
- IBM Cloud services fully integrated
- Farmer-centric: multilingual, simple, actionable
- IoT-ready architecture

---

*Document version: 1.0 — Gujarat Hackathon 2026 Architecture Plan*
*All data, scenarios, and sensor readings described herein are for planning purposes only.*
*Do not implement production code until this plan is reviewed and approved.*
