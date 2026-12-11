# Smart Salinity Advisor

An agentic AI platform for protecting coastal farmland in Gujarat through salinity monitoring, crop recommendations, reclamation planning, multilingual alerts, and an interactive health dashboard.

Built for **Gujarat Hackathon 2026 — Challenge 1**, the system combines five coordinated AI agents with a FastAPI backend and a React + TypeScript dashboard.

---

## Overview

Coastal seawater intrusion can raise soil electrical conductivity (EC), damage crops, increase reclamation costs, and reduce farmer income. Smart Salinity Advisor turns field readings into practical, understandable actions.

The platform:

- Classifies soil salinity and detects rising trends or intrusion events.
- Recommends crops based on EC tolerance, season, district, and market value.
- Generates irrigation and multi-year land reclamation plans.
- Sends English, Gujarati, and Hindi alerts.
- Displays district health, field locations, trends, and agent status.
- Runs in demo mode with deterministic sensor data or with external IBM services.

---

## Key Features

| Feature | Description |
|---|---|
| Five-agent pipeline | Salinity, crops, irrigation, alerts, and dashboard agents run in sequence. |
| Demo farmland network | Nine simulated fields across Bhavnagar, Jamnagar, and Kutch. |
| Interactive map | Leaflet polygons show field locations and salinity severity. |
| Health scoring | Fields receive a score from 0 to 100 based on measured EC. |
| Trend analysis | 30-day EC trends are classified as rising, stable, or falling. |
| Crop advisor | Filters and ranks crops using soil salinity and local conditions. |
| Reclamation planner | Estimates gypsum, drainage, leaching, timelines, and costs. |
| Trilingual alerts | Critical, warning, and information messages in EN/GU/HI. |
| IBM integration | Granite summaries are generated through watsonx.ai. |
| Resilient fallback | Works with in-memory storage and template responses when credentials are unavailable. |

---

## Demo Highlight

**Mundra Coast Field** is the main hackathon demonstration field:

- Field ID: `field-kutch-002`
- District: Kutch
- Soil EC: `18.3 dS/m`
- Classification: `Very High`
- Alert: `CRITICAL`
- Seawater intrusion scenario: Enabled

Open the dashboard, select the Mundra Coast field, and click **Run Agents Now** to execute the complete pipeline.

---

## System Architecture

```text
                         ┌──────────────────────┐
                         │  React + TypeScript  │
                         │  Vite Dashboard      │
                         └──────────┬───────────┘
                                    │ REST / JSON
                         ┌──────────▼───────────┐
                         │      FastAPI         │
                         │      API Gateway     │
                         └──────────┬───────────┘
                                    │
                         ┌──────────▼───────────┐
                         │  Agent Orchestrator  │
                         └──┬──┬──┬──┬──┬───────┘
                            │  │  │  │  │
                          1  2  3  4  5
                            │  │  │  │  │
                         ┌──▼──▼──▼──▼──▼───────┐
                         │ Monitor → Crop       │
                         │ → Irrigation → Alert │
                         │ → Dashboard          │
                         └──────────┬───────────┘
                                    │
              ┌─────────────────────┼──────────────────┐
              ▼                     ▼                  ▼
       IBM watsonx.ai       IBM Cloudant          Demo sensor
       Granite summaries    document storage       data generator
```

### Agent Pipeline

| Agent | Purpose |
|---|---|
| 1. Salinity Monitor | Calculates EC classification, health score, trend, and intrusion status. |
| 2. Crop Advisor | Selects and ranks salt-tolerant crops. |
| 3. Irrigation Planner | Recommends irrigation and multi-year reclamation actions. |
| 4. Alert Agent | Produces severity-based alerts in three languages. |
| 5. Dashboard Agent | Builds GeoJSON, field summaries, trends, and an executive summary. |

Each agent receives shared state, runs in the orchestrator-defined order, and returns an updated state dictionary. An individual agent failure becomes a fallback result, allowing the remaining pipeline to continue.

---

## Technology

### Frontend

- React 19
- TypeScript
- Vite
- Tailwind CSS
- React Router
- TanStack React Query
- Axios
- Leaflet and react-leaflet
- Recharts
- i18next

### Backend

- Python 3.11+
- FastAPI
- Pydantic
- Uvicorn
- APScheduler
- IBM watsonx.ai REST integration
- IBM Cloudant SDK
- pytest

### Deployment

- Docker and Docker Compose
- Nginx
- IBM Cloud Code Engine
- IBM Cloudant
- IBM watsonx.ai

---

## Repository Structure

```text
Smart-Salinity-Advisor/
├── backend/
│   ├── agents/          # Agent implementations
│   ├── api/             # FastAPI route modules
│   ├── data/            # Demo sensors, crops, thresholds, GeoJSON
│   ├── db/              # Cloudant client and schemas
│   ├── llm/             # Granite client and prompt templates
│   ├── tests/           # Backend tests
│   ├── config.py        # Environment-based configuration
│   ├── main.py          # Application entry point
│   └── orchestrator.py  # Agent execution pipeline
├── frontend/
│   └── src/
│       ├── api/         # API client functions
│       ├── components/  # Charts, map, layout, and UI components
│       ├── i18n/        # English, Gujarati, and Hindi resources
│       ├── pages/       # Main application screens
│       ├── types/       # Shared TypeScript interfaces
│       └── utils/       # Formatting and color utilities
├── docker-compose.yml
├── smart-salinity-advisor-plan.md
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.11 or 3.12
- Node.js 20 or newer
- npm
- Docker Desktop, for the containerized setup

IBM credentials are not required for local demo mode.

### Option A: Docker Compose

Create the backend environment file:

```powershell
copy backend\.env.example backend\.env
```

Start the application:

```powershell
docker compose up --build
```

Open:

- Frontend: http://localhost:3000
- Backend: http://localhost:8000
- API documentation: http://localhost:8000/docs

### Option B: Run Locally

#### Start the backend

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m uvicorn main:app --reload --port 8000
```

#### Start the frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

---

## Configuration

Copy [backend/.env.example](backend/.env.example) to `backend/.env` and configure the values you need.

| Variable | Purpose | Default |
|---|---|---|
| `DEMO_MODE` | Generate simulated sensor readings | `true` |
| `DEBUG` | Enable detailed API error output | `false` |
| `IBM_API_KEY` | IBM IAM key for watsonx.ai | Empty |
| `WATSONX_PROJECT_ID` | Watsonx project ID | Empty |
| `WATSONX_URL` | Watsonx regional endpoint | `https://us-south.ml.cloud.ibm.com` |
| `GRANITE_MODEL_ID` | Granite model identifier | `ibm/granite-13b-instruct-v2` |
| `CLOUDANT_URL` | IBM Cloudant URL | Empty |
| `CLOUDANT_APIKEY` | IBM Cloudant API key | Empty |
| `CORS_ORIGINS` | Allowed frontend origins | Localhost 5173 and 3000 |
| `AGENT_REFRESH_RATE_PER_HOUR` | Demo pipeline refresh frequency | `4` |
| `ALERT_WARNING_EC` | Warning threshold in dS/m | `4.0` |
| `ALERT_CRITICAL_EC` | Critical threshold in dS/m | `8.0` |

Do not commit `.env` or credentials.

When IBM credentials are absent:

- LLM text falls back to safe template responses.
- Cloudant operations use an in-memory store.
- Demo documents remain clearly marked with `is_simulated: true`.

---

## Main Screens

### Dashboard

- District summary cards
- Health scores and average EC
- Color-coded salinity classes
- District map and field polygons
- Trend sparklines
- AI executive summary
- Agent run status

### Crop Advisor

- Crop knowledge-base browsing
- EC, season, and district filters
- Field-specific recommendations
- Cultivation and tolerance guidance

### Reclamation Plan

- Recommended irrigation method
- Gypsum, drainage, and leaching actions
- Multi-year timeline
- Estimated reclamation costs

### Alert Center

- Severity filtering
- Field filtering
- English, Gujarati, and Hindi text
- Alert acknowledgement and reopening

### Settings

- Demo status
- Language selection
- Manual pipeline and cache controls

---

## API Reference

Full interactive documentation is available at `/docs` when the backend is running.

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Application and integration status |
| `GET` | `/api/fields` | List fields, optionally filtered by district |
| `GET` | `/api/fields/{field_id}` | Retrieve one field |
| `GET` | `/api/farmers/{farmer_id}` | Retrieve a demo farmer profile |
| `GET` | `/api/dashboard` | Aggregated dashboard and district summaries |
| `GET` | `/api/geodata/{district}` | GeoJSON for a district |
| `POST` | `/api/agents/run` | Run all five agents for one field |
| `POST` | `/api/agents/run-all` | Run all five agents for all fields |
| `GET` | `/api/agents/status` | Retrieve agent run status |
| `POST` | `/api/agents/cache/invalidate` | Clear the pipeline cache |
| `GET` | `/api/crops` | Browse or filter the crop database |
| `GET` | `/api/crops/recommend/{field_id}` | Crop advice for a field |
| `GET` | `/api/irrigation/{field_id}` | Irrigation and reclamation plan |
| `GET` | `/api/alerts` | List or filter alerts |
| `POST` | `/api/alerts/{alert_id}/ack` | Acknowledge an alert |
| `POST` | `/api/alerts/{alert_id}/unack` | Reopen an alert |
| `GET` | `/api/sensor-readings/{field_id}` | Retrieve simulated sensor history |
| `GET` | `/api/salinity/{field_id}` | Retrieve stored salinity reports |

---

## Testing

### Backend

```powershell
cd backend
python -m pytest tests/ -v
```

Run one test:

```powershell
python -m pytest tests/test_salinity_monitor.py::test_classify_moderate -v
```

### Frontend

```powershell
cd frontend
npx vitest run
npm run build
npm run lint
```

---

## Hackathon Demo Flow

1. Start the backend and frontend.
2. Open the dashboard and confirm the demo banner is visible.
3. Locate Mundra Coast Field on the Kutch map.
4. Review its `18.3 dS/m` EC and `CRITICAL` alert.
5. Open the field details and reclamation plan.
6. Click **Run Agents Now**.
7. Explain the five-agent sequence as the status panel updates.
8. Open Alert Center and filter for critical alerts.
9. Acknowledge or reopen an alert.
10. Switch between English, Gujarati, and Hindi.

---

## Connecting Real Sensors

The demo data interface is isolated in [backend/data/demo_sensor_data.py](backend/data/demo_sensor_data.py).

To connect real IoT sensors:

1. Replace demo sensor generation with a real sensor or gateway integration.
2. Set `DEMO_MODE=false`.
3. Configure Cloudant credentials for persistent storage.
4. Configure IBM watsonx.ai credentials for live Granite responses.
5. Validate field and reading schemas before starting the pipeline.
6. Calibrate EC thresholds against local soil-testing guidance.

All live recommendations should be validated with local agricultural experts and physical soil tests.

---

## Detailed Architecture Reference

See [smart-salinity-advisor-plan.md](smart-salinity-advisor-plan.md) for the original technical architecture, data model, implementation plan, API design, deployment plan, and hackathon presentation flow.
