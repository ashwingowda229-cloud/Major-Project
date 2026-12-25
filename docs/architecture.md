# System Architecture

**Official Project Title:** **Machine Learning-Based Traffic Flow Optimization in Smart Cities**

## 1. Architectural Overview

The system is engineered as an end-to-end intelligent transportation management platform utilizing a decoupled, modular 3-tier architecture:

```
[ Client Presentation Tier ] <== REST / JSON ==> [ Application & Intelligence Tier ] <== ORM / Joblib ==> [ Persistence & Simulation Tier ]
  - React 18 SPA (Vite)                           - FastAPI Application Engine                      - SQLite Database (SQLAlchemy)
  - Recharts Visualizations                       - ML Inference Engine (RF/XGB)                    - Serialized Models (.joblib)
  - Leaflet / OpenStreetMap                       - Genetic Algorithm Optimizer                     - SUMO Simulation XMLs / TraCI
  - Lucide Dashboard UI                           - Route Engine (NetworkX/Dijkstra)                - Analytical Queuing Engine
                                                  - Open-Meteo Weather Connector
```

## 2. Component Breakdown

### 2.1 Presentation Tier (Frontend)
- **Framework:** React 18 with Vite build tooling.
- **Components:**
  - `Navbar.jsx`: Real-time health status indicator, live weather integration, refresh trigger.
  - `Sidebar.jsx`: 21-section categorized navigation across Data, ML, Analytics, Optimization, Simulation, and Logs.
  - `TrafficMap.jsx`: Leaflet OpenStreetMap renderer with dynamic colored SVG circular markers reflecting Volume-to-Capacity Level of Service (Green, Yellow, Orange, Red) and polyline routing.
  - `SignalVisualizer.jsx`: Proportional 4-phase split visualizer comparing Baseline vs. GA-evolved green allocations.
- **Pages:** 21 dedicated views providing interactive controls, prediction simulators, and CSV report downloads.

### 2.2 Application & Intelligence Tier (Backend)
- **Framework:** FastAPI running on Uvicorn.
- **Services:**
  - `ml_service.py`: Loads Joblib binaries and handles inference with 95% confidence intervals.
  - `ga_optimizer.py`: Genetic Algorithm evolving 4-phase chromosomes subject to cycle time constraints.
  - `coordination_service.py`: Computes green-wave corridor offsets minimizing multi-intersection stops.
  - `hotspot_detector.py`: Evaluates Congestion Severity Index (CSI) from sensor volume, speed deficits, and queue lengths.
  - `route_recommender.py`: NetworkX directed graph routing using Dijkstra's algorithm.
  - `weather_service.py`: Live Open-Meteo client computing roadway friction and capacity degradation factors.

### 2.3 Persistence & Simulation Tier
- **Database:** SQLite relational database (`data/traffic_project.db`) managed via SQLAlchemy ORM with 12 structured tables.
- **Simulation:** Eclipse SUMO network (`.net.xml`), vehicle routes (`.rou.xml`), configuration (`.sumocfg`), and TraCI controller script with high-fidelity analytical micro-simulation fallback.
