"""
Machine Learning-Based Traffic Flow Optimization in Smart Cities
FastAPI Backend Application Entrypoint.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.config import (
    PROJECT_TITLE,
    APP_VERSION,
    CORS_ORIGINS,
    DEFAULT_CITY,
    SUPPORTED_CITIES,
    TRAFFIC_PROVIDER,
)
from backend.app.database import SessionLocal, run_safe_migrations
from backend.app.models.db_models import Intersection, ModelInformation, CityConfig
from backend.app.services.ml_service import load_metrics_summary
from backend.app.services.city_registry import list_all_cities

# API Routers
from backend.app.api.traffic import router as traffic_router
from backend.app.api.models_api import router as models_router
from backend.app.api.analytics import router as analytics_router
from backend.app.api.intersections import router as intersections_router
from backend.app.api.weather import router as weather_router
from backend.app.api.optimization import router as optimization_router
from backend.app.api.simulation import router as simulation_router
from backend.app.api.routes import router as routes_router
from backend.app.api.reports import router as reports_router


MODEL_FILE_MAP = {
    "Linear Regression": "ml/saved_models/traffic_regressor_lr.joblib",
    "Random Forest Regressor": "ml/saved_models/traffic_regressor_rf.joblib",
    "XGBoost Regressor": "ml/saved_models/traffic_regressor_xgb.joblib",
    "Random Forest Classifier": "ml/saved_models/traffic_classifier_rf.joblib",
    "XGBoost Classifier": "ml/saved_models/traffic_classifier_xgb.joblib",
}


def startup_event():
    """
    Runs safe non-destructive schema migrations and seeds missing reference
    metadata without deleting or overwriting existing records in data/traffic_project.db.
    """
    run_safe_migrations()
    db = SessionLocal()
    try:
        # Preserve existing Intersection rows; only seed if table is completely empty
        if db.query(Intersection).count() == 0:
            intersections = [
                Intersection(id="INT_01", name="Grand Ave & 5th St", latitude=44.9778, longitude=-93.2650, num_approaches=4, default_cycle_time=120),
                Intersection(id="INT_02", name="Grand Ave & 8th St", latitude=44.9810, longitude=-93.2680, num_approaches=4, default_cycle_time=120),
                Intersection(id="INT_03", name="Grand Ave & 12th St", latitude=44.9850, longitude=-93.2720, num_approaches=4, default_cycle_time=120),
                Intersection(id="INT_04", name="Hennepin Ave & 5th St", latitude=44.9795, longitude=-93.2725, num_approaches=4, default_cycle_time=120),
                Intersection(id="INT_05", name="Nicollet Mall & 8th St", latitude=44.9752, longitude=-93.2710, num_approaches=4, default_cycle_time=120),
                Intersection(id="INT_06", name="2nd Ave & 12th St", latitude=44.9730, longitude=-93.2760, num_approaches=4, default_cycle_time=120),
            ]
            db.add_all(intersections)
            db.commit()

        # Seed CityConfig table safely for Bengaluru Phase 1 & India Phase 2 expansion
        for cid, meta in SUPPORTED_CITIES.items():
            existing_city = db.query(CityConfig).filter_by(city_id=cid).first()
            if not existing_city:
                db.add(CityConfig(
                    city_id=cid,
                    name=meta["name"],
                    state=meta["state"],
                    country=meta["country"],
                    latitude=meta["latitude"],
                    longitude=meta["longitude"],
                    default_zoom=meta["zoom"],
                    is_pilot=meta["is_pilot"],
                    live_data_status="DEMO_MODE" if cid == DEFAULT_CITY else "UNAVAILABLE",
                ))
        db.commit()

        # Seed or repair trained UCI historical benchmark model metadata without deleting rows
        summary = load_metrics_summary()
        reg = summary.get("regression_benchmarks", {})
        clf = summary.get("classification_benchmarks", {})

        for name, m in reg.items():
            expected_path = MODEL_FILE_MAP.get(name, f"ml/saved_models/{name.lower().replace(' ', '_')}.joblib")
            existing_model = db.query(ModelInformation).filter_by(model_name=name).first()
            if not existing_model:
                db.add(ModelInformation(
                    model_name=name,
                    task_type="REGRESSION",
                    algorithm=name,
                    mae=m.get("mae"),
                    rmse=m.get("rmse"),
                    r2_score=m.get("r2"),
                    file_path=expected_path,
                ))
            elif existing_model.file_path != expected_path:
                existing_model.file_path = expected_path

        for name, m in clf.items():
            expected_path = MODEL_FILE_MAP.get(name, f"ml/saved_models/{name.lower().replace(' ', '_')}.joblib")
            existing_model = db.query(ModelInformation).filter_by(model_name=name).first()
            if not existing_model:
                db.add(ModelInformation(
                    model_name=name,
                    task_type="CLASSIFICATION",
                    algorithm=name,
                    accuracy=m.get("accuracy"),
                    f1_score=m.get("f1_score"),
                    file_path=expected_path,
                ))
            elif existing_model.file_path != expected_path:
                existing_model.file_path = expected_path
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Modern FastAPI lifespan handler executing safe startup initialization."""
    startup_event()
    yield


app = FastAPI(
    title=PROJECT_TITLE,
    description="FastAPI Backend for Machine Learning-Based Traffic Flow Optimization in Smart Cities.",
    version=APP_VERSION,
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Routers
app.include_router(traffic_router)
app.include_router(models_router)
app.include_router(analytics_router)
app.include_router(intersections_router)
app.include_router(weather_router)
app.include_router(optimization_router)
app.include_router(simulation_router)
app.include_router(routes_router)
app.include_router(reports_router)


@app.get("/")
def root():
    return {
        "project_title": PROJECT_TITLE,
        "status": "active",
        "version": APP_VERSION,
        "default_city": DEFAULT_CITY,
        "traffic_provider": TRAFFIC_PROVIDER,
        "docs_url": "/docs",
    }


@app.get("/api/cities")
def get_supported_cities():
    """Lists Bengaluru (Phase 1 Pilot) and Phase-2 India expansion cities."""
    return {
        "default_city": DEFAULT_CITY,
        "cities": list_all_cities(),
    }


@app.get("/api/health")
def health_check():
    """System health check endpoint."""
    return {
        "status": "healthy",
        "database": "connected",
        "project": PROJECT_TITLE,
        "default_city": DEFAULT_CITY,
        "traffic_provider": TRAFFIC_PROVIDER,
        "models_loaded": len(load_metrics_summary().get("regression_benchmarks", {})) > 0,
    }
