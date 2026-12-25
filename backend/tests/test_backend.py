"""
Unit and Integration Tests for FastAPI Application & Core Services.
Tests endpoint handlers and core optimization/prediction algorithms directly.
"""

import pytest
from backend.app.main import startup_event, health_check, root
from backend.app.database import SessionLocal
from backend.app.api.traffic import list_datasets, predict_traffic, classify_traffic
from backend.app.schemas.schemas import PredictionRequest, ClassificationRequest, OptimizationRequest, CorridorCoordinationRequest, RouteRequest
from backend.app.api.models_api import get_benchmarks, get_feature_importance, get_pred_vs_actual
from backend.app.api.analytics import get_trends, get_hotspots
from backend.app.api.intersections import list_intersections, get_live_map_status
from backend.app.api.optimization import run_genetic_algorithm, run_corridor_coordination
from backend.app.api.simulation import get_sumo_status, run_simulation
from backend.app.api.routes import get_route_nodes, get_route_recommendation
from backend.app.api.reports import download_csv_report


@pytest.fixture(scope="module", autouse=True)
def setup_database():
    """Initializes tables and seeds test data."""
    startup_event()
    yield


@pytest.fixture
def db_session():
    """Provides a fresh database session for each test."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_root_and_health_check():
    """Verify root and health check outputs."""
    r = root()
    assert r["status"] == "active"
    assert r["project_title"] == "Machine Learning-Based Traffic Flow Optimization in Smart Cities"

    h = health_check()
    assert h["status"] == "healthy"
    assert h["database"] == "connected"
    assert h["models_loaded"] is True


def test_list_datasets(db_session):
    """Verify primary and processed datasets listing."""
    res = list_datasets(db_session)
    assert "datasets" in res
    assert len(res["datasets"]) >= 4
    filenames = [d["filename"] for d in res["datasets"]]
    assert "metro_interstate_traffic_volume.csv" in filenames
    assert "metro_traffic_clean.csv" in filenames
    assert "metro_traffic_features.csv" in filenames


def test_model_benchmarks():
    """Verify genuine model benchmark values."""
    bench = get_benchmarks()
    reg = bench["regression_benchmarks"]
    assert "Random Forest Regressor" in reg
    assert "XGBoost Regressor" in reg
    assert reg["Random Forest Regressor"]["r2"] > 0.90
    assert reg["XGBoost Regressor"]["r2"] > 0.90

    clf = bench["classification_benchmarks"]
    assert "Random Forest Classifier" in clf
    assert clf["Random Forest Classifier"]["accuracy"] > 0.90


def test_feature_importance():
    """Verify feature importances are computed and sorted."""
    feat = get_feature_importance()
    assert len(feat["random_forest"]) > 0
    assert len(feat["xgboost"]) > 0
    assert "feature" in feat["random_forest"][0]
    assert "importance" in feat["random_forest"][0]


def test_prediction_endpoint(db_session):
    """Verify traffic volume prediction inference."""
    req = PredictionRequest(
        model_name="Random Forest Regressor",
        hour=17,
        day_of_week=2,
        month=10,
        temp_celsius=18.0,
        rain_1h=0.0,
    )
    res = predict_traffic(req, db_session)
    assert res["predicted_volume"] > 0
    assert res["model_used"] == "Random Forest Regressor"
    assert "confidence_interval" in res


def test_classification_endpoint(db_session):
    """Verify congestion level classification."""
    req = ClassificationRequest(
        model_name="Random Forest Classifier",
        hour=17,
        day_of_week=2,
        month=10,
        temp_celsius=18.0,
        rain_1h=0.0,
    )
    res = classify_traffic(req, db_session)
    assert res["predicted_category"] in ["Low Traffic", "Medium Traffic", "High Traffic"]
    assert "class_probabilities" in res


def test_analytics_and_hotspots():
    """Verify hourly profiles and hotspot identification."""
    trends = get_trends()
    assert len(trends["hourly_trends"]) == 24
    assert len(trends["daily_trends"]) == 7

    hotspots = get_hotspots(hour=17)
    assert isinstance(hotspots, list)
    assert len(hotspots) > 0
    assert "congestion_index" in hotspots[0]


def test_intersections_and_map():
    """Verify intersection metadata and live map state."""
    db = SessionLocal()
    nodes = list_intersections(db)
    db.close()
    assert len(nodes) >= 3

    live = get_live_map_status()
    assert len(live) >= 3
    assert "marker_color" in live[0]


def test_genetic_algorithm_optimizer(db_session):
    """Verify GA signal optimization adheres to all constraints."""
    req = OptimizationRequest(
        intersection_id="INT_01",
        cycle_length=120,
        demands_vph=[750.0, 240.0, 480.0, 180.0],
        population_size=20,
        generations=15,
    )
    res = run_genetic_algorithm(req, db_session)
    assert "optimized" in res
    splits = res["optimized"]["splits"]
    # 4 phases
    assert len(splits) == 4
    # All between 10 and 60
    for g in splits:
        assert 10 <= g <= 60
    # Sum constraint: 120 - 16 = 104
    assert sum(splits) == 104
    assert res["improvements"]["delay_reduction_percent"] > 0


def test_corridor_coordination():
    """Verify corridor offset green wave calculation."""
    req = CorridorCoordinationRequest(cycle_length=120, progression_speed_kmh=45.0)
    res = run_corridor_coordination(req)
    assert len(res["junctions"]) >= 3
    assert res["coordination_benefits"]["stop_reduction_percent"] > 0


def test_simulation_runner(db_session):
    """Verify before-and-after simulation benchmark."""
    status = get_sumo_status()
    assert "is_installed" in status

    sim = run_simulation(db_session)
    assert "baseline_scenario" in sim
    assert "optimized_scenario" in sim
    assert "percentage_improvements" in sim
    assert sim["percentage_improvements"]["waiting_time_reduction_percent"] > 0


def test_route_recommendation(db_session):
    """Verify Dijkstra route calculation."""
    nodes = get_route_nodes()
    assert len(nodes) >= 4

    req = RouteRequest(source_id="INT_01", destination_id="INT_03")
    rec = get_route_recommendation(req, db_session)
    assert "shortest_distance_route" in rec
    assert "congestion_aware_fastest_route" in rec


def test_reports_generation(db_session):
    """Verify CSV report exports."""
    resp = download_csv_report("model_benchmarks", db_session)
    assert resp.status_code == 200
    assert "Model Name" in resp.body.decode()


def test_stage1_safe_migration_and_bengaluru_config(db_session):
    """Verify Stage 1 safe migrations, preserved records, Bengaluru config, and model paths."""
    from pathlib import Path
    from sqlalchemy import inspect
    from backend.app.database import engine
    from backend.app.models.db_models import CityConfig, Intersection, ModelInformation

    table_names = set(inspect(engine).get_table_names())
    for expected in [
        "cities",
        "road_segments",
        "traffic_observations",
        "traffic_prediction_horizons",
        "intersections",
        "model_information",
    ]:
        assert expected in table_names

    # Existing intersections must be preserved untouched
    assert db_session.query(Intersection).count() >= 6

    # Bengaluru must be seeded as the Phase 1 pilot city
    blr = db_session.query(CityConfig).filter_by(city_id="bengaluru").first()
    assert blr is not None
    assert blr.is_pilot is True
    assert round(blr.latitude, 2) == 12.97

    # All ModelInformation rows must reference existing .joblib files
    models = db_session.query(ModelInformation).all()
    assert len(models) == 5
    for m in models:
        assert Path(m.file_path).exists(), f"Missing model file for {m.model_name}: {m.file_path}"


def test_stage1_sumo_honest_reporting():
    """Verify SUMO network validation and honest non-executed status when SUMO is absent."""
    status = get_sumo_status()
    assert "network_valid" in status
    assert "network_validation" in status
    assert status["network_valid"] is True
    assert status["network_validation"]["connection_count"] == 16
    assert status["network_validation"]["phase_count"] == 8


def test_live_traffic_demo_and_mocked_tomtom(db_session, monkeypatch):
    """Verify live/demo endpoint behavior, partial unavailable Grey segments, and mocked TomTom parsing."""
    from backend.app.api.traffic import get_live_traffic, get_area_traffic, get_single_road_traffic, search_traffic_locations
    from backend.app.services import traffic_provider

    # 1. Default demonstration snapshot for Bengaluru
    snap = get_live_traffic(city="bengaluru", refresh=True, db=db_session)
    assert snap["city"]["city_id"] == "bengaluru"
    assert snap["is_live"] is False
    assert snap["is_demonstration"] is True
    assert len(snap["roads"]) == 20
    # Deliberate coverage gap roads must report UNAVAILABLE / Grey
    grey_roads = [r for r in snap["roads"] if r["congestion_level"] == "UNAVAILABLE"]
    assert len(grey_roads) >= 2
    assert grey_roads[0]["color_code"] == "#9ca3af"
    assert grey_roads[0]["current_speed_kmh"] is None

    # 2. Area filter & single road lookup
    area = get_area_traffic(q="Outer Ring Road", city="bengaluru", db=db_session)
    assert area["matched_count"] >= 3

    road = get_single_road_traffic(road_id="BLR_RD_05", city="bengaluru", db=db_session)
    assert road["road_id"] == "BLR_RD_05"
    assert "recent_observations" in road

    # 3. Search locations in Bengaluru
    search_res = search_traffic_locations(q="Silk Board", city="bengaluru")
    assert search_res["count"] >= 1
    assert any("Silk Board" in item["name"] for item in search_res["results"])

    # 4. Mocked TomTom API response parsing
    class FakeResp:
        status_code = 200
        def json(self):
            return {
                "flowSegmentData": {
                    "currentSpeed": 22,
                    "freeFlowSpeed": 55,
                    "currentTravelTime": 180,
                    "freeFlowTravelTime": 72,
                    "confidence": 0.96,
                    "roadClosure": False,
                }
            }

    monkeypatch.setattr(traffic_provider.requests, "get", lambda *a, **kw: FakeResp())
    tt = traffic_provider.TomTomTrafficProvider(api_key="dummy_test_key")
    seg_res = tt.fetch_segment_flow("BLR_RD_05", "ORR IT Corridor", 12.94, 77.69)
    assert seg_res["is_live"] is True
    assert seg_res["current_speed_kmh"] == 22.0
    assert seg_res["congestion_level"] == "HEAVY"
    assert seg_res["expected_delay_sec"] == 108.0


def test_bengaluru_smart_routing_and_horizon_prediction(db_session):
    """Verify multi-alternative connected Bengaluru routing and 15/30/60m forecasts."""
    from backend.app.api.traffic import get_horizon_predictions
    from backend.app.main import get_supported_cities

    cities = get_supported_cities()
    assert cities["default_city"] == "bengaluru"
    assert len(cities["cities"]) >= 6

    # Smart Bengaluru routing (Silk Board -> Whitefield)
    req = RouteRequest(origin="Silk Board", destination="Whitefield", city="bengaluru")
    res = get_route_recommendation(req, db_session)
    assert res["city"] == "bengaluru"
    assert len(res["routes"]) >= 2
    assert res["routes"][0]["estimated_travel_time_sec"] <= res["routes"][1]["estimated_travel_time_sec"]

    # 15/30/60-min horizon predictions (must clearly state unvalidated if < 100 live records)
    preds = get_horizon_predictions(road_id="BLR_RD_05", city="bengaluru", db=db_session)
    assert len(preds["predictions"]) == 1
    horizons = preds["predictions"][0]["horizons"]
    assert [h["horizon_minutes"] for h in horizons] == [15, 30, 60]
    assert "validation_summary" in preds


def test_bengaluru_signal_optimization_and_analytics(db_session):
    """Verify /api/optimization/signal and /api/analytics/summary endpoints."""
    from backend.app.api.optimization import optimize_signal_and_validate
    from backend.app.api.analytics import get_analytics_summary

    req = OptimizationRequest(
        intersection_id="BLR_SILKBOARD",
        cycle_length=120,
        demands_vph=[900.0, 280.0, 540.0, 200.0],
        population_size=20,
        generations=15,
        run_simulation=True,
    )
    opt = optimize_signal_and_validate(req, db_session)
    assert opt["intersection"]["intersection_id"] == "BLR_SILKBOARD"
    assert sum(opt["optimized"]["splits"]) == 104
    assert "simulation_validation" in opt
    assert opt["simulation_validation"]["sumo_executed"] is False

    summary = get_analytics_summary(city="bengaluru", db=db_session)
    assert summary["city"]["city_id"] == "bengaluru"
    assert len(summary["congestion_distribution"]) == 5
    assert summary["database_record_counts"]["traffic_observations"] > 0


