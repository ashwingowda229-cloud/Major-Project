"""
SQLAlchemy Database Models for Traffic Management System.
Preserves all 12 existing relational database tables and adds safe extension
tables for multi-city support, live traffic observations, and 15/30/60-min
ML traffic forecasting.
"""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from backend.app.database import Base


def utc_now():
    """Timezone-aware UTC timestamp factory replacing deprecated datetime.utcnow."""
    return datetime.now(timezone.utc)


# ==============================================================================
# EXISTING 12 TABLES (Preserved intact for existing data/traffic_project.db rows)
# ==============================================================================

class UploadedDataset(Base):
    __tablename__ = "uploaded_datasets"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    row_count = Column(Integer, default=0)
    col_count = Column(Integer, default=0)
    file_size_kb = Column(Float, default=0.0)
    upload_time = Column(DateTime, default=utc_now)
    status = Column(String(50), default="RAW")  # RAW, CLEANED, ENGINEERED
    description = Column(String(255), nullable=True)


class DatasetProcessingHistory(Base):
    __tablename__ = "dataset_processing_history"

    id = Column(Integer, primary_key=True, index=True)
    dataset_name = Column(String(255), nullable=False)
    operation = Column(String(100), nullable=False)  # Preprocessing, Feature Engineering, Outlier Removal
    records_in = Column(Integer, default=0)
    records_out = Column(Integer, default=0)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)


class ModelInformation(Base):
    __tablename__ = "model_information"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(100), nullable=False, unique=True)
    task_type = Column(String(50), nullable=False)  # REGRESSION, CLASSIFICATION
    algorithm = Column(String(100), nullable=False)
    mae = Column(Float, nullable=True)
    rmse = Column(Float, nullable=True)
    r2_score = Column(Float, nullable=True)
    accuracy = Column(Float, nullable=True)
    f1_score = Column(Float, nullable=True)
    file_path = Column(String(512), nullable=False)
    created_at = Column(DateTime, default=utc_now)


class PredictionHistory(Base):
    __tablename__ = "prediction_history"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(100), nullable=False)
    hour = Column(Integer, nullable=False)
    day_of_week = Column(Integer, nullable=False)
    temp_celsius = Column(Float, default=20.0)
    rain_1h = Column(Float, default=0.0)
    predicted_volume = Column(Float, nullable=False)
    inputs_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)


class ClassificationHistory(Base):
    __tablename__ = "classification_history"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(100), nullable=False)
    hour = Column(Integer, nullable=False)
    predicted_category = Column(String(50), nullable=False)  # Low Traffic, Medium Traffic, High Traffic
    confidence = Column(Float, default=1.0)
    inputs_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)


class Intersection(Base):
    __tablename__ = "intersections"

    id = Column(String(50), primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    num_approaches = Column(Integer, default=4)
    default_cycle_time = Column(Integer, default=120)
    is_active = Column(Boolean, default=True)


class TrafficRecord(Base):
    __tablename__ = "traffic_records"

    id = Column(Integer, primary_key=True, index=True)
    intersection_id = Column(String(50), ForeignKey("intersections.id"), nullable=False)
    timestamp = Column(DateTime, default=utc_now)
    vehicle_count = Column(Integer, default=0)
    avg_speed_kmh = Column(Float, default=45.0)
    avg_delay_sec = Column(Float, default=15.0)
    queue_length_m = Column(Float, default=10.0)
    congestion_level = Column(String(50), default="Low Traffic")


class SignalOptimizationRun(Base):
    __tablename__ = "signal_optimization_runs"

    id = Column(Integer, primary_key=True, index=True)
    intersection_id = Column(String(50), nullable=False)
    algorithm = Column(String(100), default="Genetic Algorithm")
    cycle_length = Column(Integer, default=120)
    baseline_delay_sec = Column(Float, default=0.0)
    optimized_delay_sec = Column(Float, default=0.0)
    improvement_percent = Column(Float, default=0.0)
    created_at = Column(DateTime, default=utc_now)

    timings = relationship("SignalTiming", back_populates="optimization_run", cascade="all, delete-orphan")


class SignalTiming(Base):
    __tablename__ = "signal_timings"

    id = Column(Integer, primary_key=True, index=True)
    optimization_run_id = Column(Integer, ForeignKey("signal_optimization_runs.id"), nullable=False)
    phase_1_green = Column(Integer, nullable=False)
    phase_2_green = Column(Integer, nullable=False)
    phase_3_green = Column(Integer, nullable=False)
    phase_4_green = Column(Integer, nullable=False)
    yellow_time = Column(Integer, default=3)
    all_red_time = Column(Integer, default=1)

    optimization_run = relationship("SignalOptimizationRun", back_populates="timings")


class SimulationRun(Base):
    __tablename__ = "simulation_runs"

    id = Column(Integer, primary_key=True, index=True)
    scenario_type = Column(String(100), nullable=False)
    engine = Column(String(100), nullable=False)
    duration_seconds = Column(Integer, default=3600)
    total_vehicles_served = Column(Integer, default=0)
    avg_waiting_time_sec = Column(Float, default=0.0)
    avg_queue_length_veh = Column(Float, default=0.0)
    total_vehicle_stops = Column(Integer, default=0)
    created_at = Column(DateTime, default=utc_now)

    metrics = relationship("SimulationPerformanceMetric", back_populates="simulation_run", cascade="all, delete-orphan")


class SimulationPerformanceMetric(Base):
    __tablename__ = "simulation_performance_metrics"

    id = Column(Integer, primary_key=True, index=True)
    simulation_run_id = Column(Integer, ForeignKey("simulation_runs.id"), nullable=False)
    metric_name = Column(String(100), nullable=False)
    baseline_val = Column(Float, nullable=False)
    optimized_val = Column(Float, nullable=False)
    improvement_percent = Column(Float, nullable=False)

    simulation_run = relationship("SimulationRun", back_populates="metrics")


class RouteRecommendation(Base):
    __tablename__ = "route_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(String(50), nullable=False)
    destination_id = Column(String(50), nullable=False)
    shortest_dist_m = Column(Float, nullable=False)
    shortest_time_sec = Column(Float, nullable=False)
    fastest_dist_m = Column(Float, nullable=False)
    fastest_time_sec = Column(Float, nullable=False)
    time_saved_sec = Column(Float, nullable=False)
    created_at = Column(DateTime, default=utc_now)


# ==============================================================================
# NEW ADDITIVE TABLES (Phase-1 Bengaluru & India-wide Live Traffic Architecture)
# ==============================================================================

class CityConfig(Base):
    __tablename__ = "cities"

    city_id = Column(String(50), primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    state = Column(String(100), nullable=False)
    country = Column(String(100), default="India")
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    default_zoom = Column(Integer, default=12)
    is_pilot = Column(Boolean, default=False)
    live_data_status = Column(String(50), default="DEMO_MODE")  # LIVE_API, DEMO_MODE, UNAVAILABLE
    created_at = Column(DateTime, default=utc_now)


class RoadSegment(Base):
    __tablename__ = "road_segments"

    road_id = Column(String(100), primary_key=True, index=True)
    city_id = Column(String(50), ForeignKey("cities.city_id"), nullable=False, index=True)
    road_name = Column(String(255), nullable=False)
    area_name = Column(String(255), nullable=True)
    start_lat = Column(Float, nullable=False)
    start_lon = Column(Float, nullable=False)
    end_lat = Column(Float, nullable=False)
    end_lon = Column(Float, nullable=False)
    road_class = Column(String(50), default="arterial")
    speed_limit_kmh = Column(Float, nullable=True)
    data_source = Column(String(100), nullable=False, default="OpenStreetMap")
    created_at = Column(DateTime, default=utc_now)


class TrafficObservation(Base):
    __tablename__ = "traffic_observations"

    id = Column(Integer, primary_key=True, index=True)
    city_id = Column(String(50), ForeignKey("cities.city_id"), nullable=False, index=True)
    road_id = Column(String(100), nullable=False, index=True)
    road_name = Column(String(255), nullable=False)
    provider = Column(String(50), nullable=False)  # tomtom, mappls, demo
    is_demonstration = Column(Boolean, default=True)
    current_speed_kmh = Column(Float, nullable=True)
    free_flow_speed_kmh = Column(Float, nullable=True)
    travel_time_sec = Column(Float, nullable=True)
    congestion_level = Column(String(50), default="UNAVAILABLE")  # LOW, MODERATE, HEAVY, SEVERE, UNAVAILABLE
    color_code = Column(String(20), default="#9ca3af")  # Grey when unavailable
    data_source = Column(String(100), nullable=False)
    observed_at = Column(DateTime, default=utc_now, index=True)
    raw_payload_json = Column(Text, nullable=True)


class TrafficPredictionHorizon(Base):
    __tablename__ = "traffic_prediction_horizons"

    id = Column(Integer, primary_key=True, index=True)
    city_id = Column(String(50), ForeignKey("cities.city_id"), nullable=False, index=True)
    road_id = Column(String(100), nullable=False, index=True)
    horizon_minutes = Column(Integer, nullable=False)  # 15, 30, or 60
    model_name = Column(String(100), nullable=False)
    predicted_speed_kmh = Column(Float, nullable=True)
    predicted_volume = Column(Float, nullable=True)
    predicted_congestion = Column(String(50), nullable=False)
    confidence_note = Column(String(255), nullable=True)
    target_time = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=utc_now)
