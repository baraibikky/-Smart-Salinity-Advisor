# AGENTS.md

This file provides guidance to agents when working with code in this repository.

---

## Project

**Smart Salinity Ingress & Coastal Farmland Protection Advisor**
Gujarat Hackathon 2026 — Challenge 1. Five AI agents powered by IBM Granite LLM
that monitor soil salinity, recommend crops, plan irrigation/reclamation, send
farmer alerts, and serve a coastal farmland health dashboard.

---

## Build / Run / Test Commands

```bash
# ── Local dev (no Docker) ────────────────────────────────────────────────
cd backend
pip install -r requirements.txt
cp .env.example .env          # fill in IBM credentials
uvicorn main:app --reload --port 8000
# API docs: http://localhost:8000/docs

# ── Run ALL backend tests ─────────────────────────────────────────────────
cd backend
pytest tests/ -v

# ── Run a SINGLE test ─────────────────────────────────────────────────────
pytest tests/test_salinity_monitor.py::test_classify_moderate -v

# ── Docker (full stack) ───────────────────────────────────────────────────
docker-compose up --build
# Backend: http://localhost:8000  |  Frontend: http://localhost:3000

# ── Frontend ──────────────────────────────────────────────────────────────
cd frontend
npm install
npm run dev       # Vite dev server on http://localhost:5173
npm run build     # Production build → dist/
npx vitest run    # Run frontend tests
```

---

## Project-Specific Patterns

### Agent Pipeline
- All agents live in `backend/agents/`. Each is a class with **`.run(shared_state: dict) -> dict`** — they mutate and return `shared_state`; they never call each other.
- Execution order is strictly enforced in `backend/orchestrator.py`: Agent 1 → 2 → 3 → 4 → 5.
- Agent 3 (irrigation planner) reads both `shared_state["salinity_report"]` AND `shared_state["crop_recommendation"]` — it runs after both.
- If any agent fails, the orchestrator logs the error, sets `{"error": "...", "fallback": True}` for that key, and continues. Never abort the pipeline.

### LLM Fallback Convention
- Every Granite call returns a string starting with `[FALLBACK]` when the IBM API is unavailable.
- The calling agent must set `llm_fallback: True` on its output document when this occurs.
- **Never silently swallow LLM errors** — always populate the LLM text field with a fallback string.

### Demo Data
- `backend/data/demo_sensor_data.py` is the **only** file that changes when real IoT sensors are wired up. All agent logic reads through the same interface.
- Every Cloudant document written in demo mode **must** include `"is_simulated": True`.
- The `_RNG = random.Random(42)` seed in `demo_sensor_data.py` makes data deterministic — do not change the seed or tests will break.

### Cloudant Client
- Always use `db.seed_document()` (not `upsert_document`) during seeding — it is idempotent.
- `db.is_available()` returns False when credentials are absent; all code paths that call Cloudant must tolerate this (in-memory fallback is always active).

### Prompt Templates
- All 5 Granite prompt strings live in `backend/llm/prompt_templates.py` — **never** embed prompts inside agent files.
- Prompts end with a disclaimer sentence — do not remove it.

### Environment / Config
- `backend/config.py` is the single source of truth for all settings; import `from config import settings`.
- IBM credentials are **never** hardcoded — always read from env vars.
- `settings.DEMO_MODE = True` by default; set `DEMO_MODE=false` only when real sensors are connected.

### Salinity Classification
- Thresholds are loaded from `backend/data/salinity_thresholds.json` — do not hardcode EC values.
- Health score formula: `max(0, min(100, round(100 - ec * 4.5)))`
- Trend thresholds: > +10% = rising; < -10% = falling (30-day rolling window, 7d vs 23d).

### Testing
- Tests in `backend/tests/` use `mock_granite` fixture from `conftest.py` to skip real IBM API calls.
- Use `monkeypatch.setattr("agents.alert_agent._check_dedup", lambda *a, **k: False)` to bypass the 24-hour alert dedup in tests.
- API integration tests in `test_api_routes.py` use FastAPI `TestClient` — no server needed.

### Frontend
- Tailwind v4 is used via `@tailwindcss/vite` plugin — **no** `tailwind.config.js` or PostCSS config needed.
- Theme colours are hard-coded inline: bg `#001141`, surface `#0a1f5c`, border `#1e3a8a`, IBM blue `#0F62FE`.
- Leaflet requires a CSS side-effect import (`leaflet/dist/leaflet.css`) in `DistrictMap.tsx` and z-index fixes in `index.css` (`leaflet-pane z-index: 10`).
- Vitest setup (`src/tests/setup.ts`) mocks `leaflet`, `react-leaflet`, `window.matchMedia`, and `ResizeObserver` — required for jsdom compatibility.
- `AlertBadge` renders emoji + text as sibling nodes; test with `getByText(new RegExp(level))` not exact string.
- `SalinityClass` used as `unused import` — `type` keyword required to avoid TS/linter errors in components.
- All API query keys follow pattern `['dashboard']`, `['crops', params]`, `['alerts', level]`, `['fields']` — match these exactly when calling `invalidateQueries`.

---

## Key File Map

| File | Purpose |
|---|---|
| `backend/config.py` | All settings/env vars |
| `backend/orchestrator.py` | Runs agents 1→2→3→4→5 |
| `backend/agents/salinity_monitor.py` | Agent 1 — EC classification, trend, intrusion |
| `backend/agents/crop_advisor.py` | Agent 2 — crop ranking by EC/season/district |
| `backend/agents/irrigation_planner.py` | Agent 3 — irrigation method + reclamation plan |
| `backend/agents/alert_agent.py` | Agent 4 — tiered alerts in EN/GU/HI |
| `backend/agents/dashboard_agent.py` | Agent 5 — GeoJSON + sparkline + LLM summary |
| `backend/llm/granite_client.py` | IBM watsonx.ai REST wrapper |
| `backend/llm/prompt_templates.py` | All 5 Granite prompt strings |
| `backend/data/demo_sensor_data.py` | 9 fields × 90 days simulated readings |
| `backend/data/crop_knowledge_base.json` | 15 crops with EC tolerance data |
| `backend/data/salinity_thresholds.json` | EC class thresholds, alert rules |
| `backend/data/district_geodata.json` | GeoJSON polygons for 9 demo fields |
| `backend/db/cloudant_client.py` | Cloudant CRUD + in-memory fallback |
| `backend/db/schemas.py` | All Pydantic models |
| `smart-salinity-advisor-plan.md` | Full architecture & implementation plan |
| `frontend/src/types/index.ts` | All TypeScript interfaces mirroring Pydantic models |
| `frontend/src/api/dashboard.ts` | Dashboard/agents/alerts/sensors API functions |
| `frontend/src/api/crops.ts` | Crops/fields/irrigation API functions |
| `frontend/src/utils/salinity.ts` | Colour maps, formatEC, formatCostINR, timeAgo |
| `frontend/src/i18n/en.json` | All translation keys (EN; gu.json + hi.json also exist) |

---

## Hackathon Demo
The demo scenario is in `smart-salinity-advisor-plan.md` Section 23.
The "Run Agents Now" button calls `POST /api/agents/run-all`.
Mundra Coast Field (`field-kutch-002`, EC 18.3 dS/m) is the most dramatic demo field.
