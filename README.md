# Machine Learning-Based Traffic Flow Optimization in Smart Cities

A full-stack B.Tech Major Project implementing an Intelligent Transportation System (ITS) with **Bengaluru, Karnataka** as the Phase-1 pilot city and an India-wide expandable architecture for Phase 2.

---

## Key Capabilities

### Six Core Platform Sections
1. **Traffic Map:** Interactive Bengaluru OpenStreetMap / CartoDB Dark map showing road segments color-coded by traffic condition (**Green** Low, **Yellow** Moderate, **Orange** Heavy, **Red** Severe, **Grey** Unavailable), live/demo mode indicators, and timestamps.
2. **Location Search:** Multi-source geocoding (`TomTom Search` / curated verified Bengaluru corridor index / `OpenStreetMap Nominatim`) with road-level speed, congestion, travel time, and explicit unavailable-metric handling.
3. **Smart Route Planner:** Connected NetworkX road-network & live-provider routing returning the **Best Recommended Route** plus **up to 2 Alternative Routes**, comparing distance, ETA, congestion, and expected delay.
4. **Traffic Prediction (15 / 30 / 60-Min):** Short-horizon speed and congestion forecasts integrating Open-Meteo Bengaluru weather modifiers, with an explicit chronological validation gate (`ml/scripts/train_bengaluru_models.py`) and separate preserved UCI Metro historical benchmark models.
5. **Analytics Dashboard:** Database-backed congestion tier breakdown, road speed comparisons, observation timelines, route savings logs, signal optimization history, and CSV exports.
6. **Signal Optimization & SUMO Validation:** 4-phase **Genetic Algorithm** (`backend/app/services/ga_optimizer.py`) minimizing Webster delay and queues under strict green-time and cycle-length constraints, paired with SUMO/TraCI integration and XML network validation (`simulation/networks/intersection.net.xml`).

All dataset upload, preprocessing, feature engineering, model evaluation, explainability, and historical benchmark pages are preserved under **Advanced Tools** in the sidebar.

---

## Technology Stack

- **Frontend:** React 18, Vite 5, JavaScript, Recharts, React Leaflet, Axios, Lucide React
- **Backend:** Python 3.13, FastAPI, Uvicorn, Pydantic, SQLAlchemy
- **Database:** SQLite (`data/traffic_project.db`, configurable to PostgreSQL via `DATABASE_URL`)
- **Machine Learning & Routing:** Scikit-learn, XGBoost, Pandas, NumPy, Joblib, NetworkX
- **Optimization & Simulation:** Custom Python Genetic Algorithm, Eclipse SUMO / TraCI XMLs
- **Weather & Traffic Providers:** Open-Meteo API, TomTom Traffic API, Mappls (MapmyIndia) OAuth2 API, Demonstration Mode fallback

---

## Project Structure

```text
Traffic_Flow_Optimization/
├── .vscode/                    # VS Code settings, tasks, debug launch configs & extensions
├── backend/
│   ├── app/
│   │   ├── api/                # FastAPI routers (/api/traffic, /api/routes, /api/optimization, /api/analytics, ...)
│   │   ├── models/             # SQLAlchemy ORM models (16 tables)
│   │   ├── schemas/            # Pydantic validation schemas
│   │   ├── services/           # traffic_provider, geocoding_service, route_optimizer, ga_optimizer, ...
│   │   ├── config.py           # Environment & city registry config
│   │   ├── database.py         # SQLite/PostgreSQL engine & safe migrations
│   │   └── main.py             # FastAPI application entrypoint
│   ├── tests/                  # Pytest suite (test_backend.py)
│   ├── .env.example            # Backend environment template
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/         # Navbar, Sidebar, TrafficMap, SignalVisualizer
│   │   ├── pages/              # 6 core pages, Command Center, and Advanced Tools pages
│   │   ├── services/api.js     # Axios client
│   │   └── utils/constants.js
│   ├── vite.config.js
│   └── package.json
├── ml/
│   ├── datasets/processed/     # Cleaned & engineered CSVs (raw datasets gitignored)
│   ├── saved_models/           # Evaluation JSON summaries (.joblib binaries gitignored)
│   └── scripts/                # Preprocessing, feature engineering, UCI & Bengaluru training
├── simulation/
│   ├── configs/                # simulation.sumocfg, corridor.sumocfg
│   ├── networks/               # intersection.net.xml, corridor_4way.net.xml (16 connections, 8 phases)
│   ├── routes/                 # routes.rou.xml, traffic_routes.rou.xml
│   └── traci_controller.py     # TraCI signal controller + analytical benchmark fallback
└── docs/                       # Architecture & dataset documentation
```

---

## Quick Setup & Run

### 1. Install Dependencies
```powershell
pip install -r backend/requirements.txt
npm --prefix frontend install
```

### 2. Configure Environment Variables (Optional for Live APIs)
Copy `backend/.env.example` to `backend/.env`:
```env
DEFAULT_CITY="bengaluru"
DATABASE_URL="sqlite:///data/traffic_project.db"
TRAFFIC_PROVIDER="demo"          # Change to "tomtom" or "mappls" when credentials are ready
TOMTOM_API_KEY=""
MAPPLS_CLIENT_ID=""
MAPPLS_CLIENT_SECRET=""
```
Never commit `.env` files or API keys to GitHub. Without API keys, the system runs in **Demonstration Mode** and never labels simulated profiles as live traffic.

### 3. Run in VS Code
Open this folder in **VS Code**:
```powershell
code .
```
- **Run Tasks (`Ctrl+Shift+P` → `Tasks: Run Task`):**
  - `Start Full Stack (Backend + Frontend)` — starts Uvicorn (`127.0.0.1:8000`) and Vite (`0.0.0.0:5173`)
  - `Run Backend Tests (Pytest)` — runs `backend/tests/test_backend.py`
  - `Build Frontend Production Bundle` — verifies Vite production build
  - `Start Cloudflare Quick Tunnel` — shares `http://127.0.0.1:5173` remotely via HTTPS
- **Debug (`F5`):** Use **"FastAPI Backend (Uvicorn)"** or **"Pytest: Backend Suite"** in Run and Debug.

### 4. Run Manually from Terminal
```powershell
# Terminal 1: Backend API
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2: Frontend Dashboard
npm --prefix frontend run dev -- --host 0.0.0.0 --port 5173
```
Open `http://127.0.0.1:5173` in your browser (Swagger docs at `http://127.0.0.1:8000/docs`).

---

## Testing
```powershell
python -m pytest backend/tests/test_backend.py -v
npm --prefix frontend run build
```

---

## Important Limitations & Scientific Honesty Notes
- **Live Traffic Credentials:** If `TOMTOM_API_KEY` or `MAPPLS_CLIENT_ID`/`SECRET` are absent, road metrics run in **Demonstration Mode**. Unavailable segments render **Grey**.
- **Bengaluru ML Forecasting Gate:** Local 15/30/60-min ML models require `>= 100` chronological non-demonstration observations (`ml/scripts/train_bengaluru_models.py`); until collected, projections are clearly marked as unvalidated diurnal/weather baselines. Existing UCI Metro Interstate models are preserved strictly as historical Minnesota benchmarks.
- **SUMO Execution:** Native TraCI simulation requires Eclipse SUMO installed (`SUMO_HOME` + `sumo` on PATH). If SUMO is not installed, `sumo_executed` reports `False` and an analytical queuing benchmark is clearly labelled.
- **Phase-2 Indian Cities:** Mumbai, Delhi NCR, Hyderabad, Chennai, and Pune are registered in the architecture and report unavailable corridor coverage until validated.
