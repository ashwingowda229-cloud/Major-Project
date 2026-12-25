"""
Application Configuration, Environment Loading, and City Registry Constants.
API credentials are read strictly from backend environment variables (.env) and
are never exposed to the frontend or persisted in SQLite.
"""

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

# Base Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
ML_DIR = PROJECT_ROOT / "ml"
DATA_DIR = PROJECT_ROOT / "data"
SIMULATION_DIR = PROJECT_ROOT / "simulation"

# Load .env files if python-dotenv is available (backend/.env overrides root .env)
if load_dotenv is not None:
    root_env = PROJECT_ROOT / ".env"
    backend_env = BACKEND_DIR / ".env"
    if root_env.exists():
        load_dotenv(dotenv_path=root_env, override=False)
    if backend_env.exists():
        load_dotenv(dotenv_path=backend_env, override=True)

# Ensure data directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
(ML_DIR / "datasets" / "raw").mkdir(parents=True, exist_ok=True)
(ML_DIR / "datasets" / "processed").mkdir(parents=True, exist_ok=True)
(ML_DIR / "saved_models").mkdir(parents=True, exist_ok=True)
(SIMULATION_DIR / "results").mkdir(parents=True, exist_ok=True)


def _resolve_database_url() -> str:
    """
    Resolves DATABASE_URL while preserving the existing data/traffic_project.db
    default and supporting future PostgreSQL migration via environment variable.
    """
    raw_url = os.getenv("DATABASE_URL", "").strip()
    if not raw_url:
        return f"sqlite:///{DATA_DIR / 'traffic_project.db'}"

    # Normalize relative SQLite path (e.g. sqlite:///data/traffic_project.db)
    if raw_url.startswith("sqlite:///") and not raw_url.startswith("sqlite:////"):
        rel_part = raw_url.replace("sqlite:///", "", 1)
        candidate = Path(rel_part)
        if not candidate.is_absolute():
            return f"sqlite:///{(PROJECT_ROOT / candidate).resolve()}"
    return raw_url


# Database
DATABASE_URL = _resolve_database_url()

# Official Project Title (Must remain unchanged)
PROJECT_TITLE = "Machine Learning-Based Traffic Flow Optimization in Smart Cities"
APP_VERSION = "1.1.0"

# Phase-1 Pilot City & Phase-2 India Expansion Registry
DEFAULT_CITY = os.getenv("DEFAULT_CITY", "bengaluru").strip().lower() or "bengaluru"

SUPPORTED_CITIES = {
    "bengaluru": {
        "city_id": "bengaluru",
        "name": "Bengaluru",
        "state": "Karnataka",
        "country": "India",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "zoom": 12,
        "is_pilot": True,
        "phase": "Phase 1 (Primary Pilot)",
    },
    "mumbai": {
        "city_id": "mumbai",
        "name": "Mumbai",
        "state": "Maharashtra",
        "country": "India",
        "latitude": 19.0760,
        "longitude": 72.8777,
        "zoom": 12,
        "is_pilot": False,
        "phase": "Phase 2 (Expansion Ready)",
    },
    "delhi": {
        "city_id": "delhi",
        "name": "Delhi NCR",
        "state": "Delhi",
        "country": "India",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "zoom": 12,
        "is_pilot": False,
        "phase": "Phase 2 (Expansion Ready)",
    },
    "hyderabad": {
        "city_id": "hyderabad",
        "name": "Hyderabad",
        "state": "Telangana",
        "country": "India",
        "latitude": 17.3850,
        "longitude": 78.4867,
        "zoom": 12,
        "is_pilot": False,
        "phase": "Phase 2 (Expansion Ready)",
    },
    "chennai": {
        "city_id": "chennai",
        "name": "Chennai",
        "state": "Tamil Nadu",
        "country": "India",
        "latitude": 13.0827,
        "longitude": 80.2707,
        "zoom": 12,
        "is_pilot": False,
        "phase": "Phase 2 (Expansion Ready)",
    },
    "pune": {
        "city_id": "pune",
        "name": "Pune",
        "state": "Maharashtra",
        "country": "India",
        "latitude": 18.5204,
        "longitude": 73.8567,
        "zoom": 12,
        "is_pilot": False,
        "phase": "Phase 2 (Expansion Ready)",
    },
}

# Backend-only Traffic Provider Configuration (never exposed to frontend)
TRAFFIC_PROVIDER = os.getenv("TRAFFIC_PROVIDER", "demo").strip().lower() or "demo"
TOMTOM_API_KEY = os.getenv("TOMTOM_API_KEY", "").strip()
MAPPLS_CLIENT_ID = os.getenv("MAPPLS_CLIENT_ID", "").strip()
MAPPLS_CLIENT_SECRET = os.getenv("MAPPLS_CLIENT_SECRET", "").strip()

# CORS
CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "*",
]
