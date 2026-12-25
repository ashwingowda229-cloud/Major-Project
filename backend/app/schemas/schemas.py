"""
Pydantic Schemas for API Request and Response Validation.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field


# Dataset Schemas
class DatasetInfo(BaseModel):
    id: Optional[int] = None
    filename: str
    row_count: int
    col_count: int
    file_size_kb: float
    status: str
    description: Optional[str] = None
    upload_time: Optional[datetime] = None


# Prediction Schemas
class PredictionRequest(BaseModel):
    model_name: str = Field(default="Random Forest Regressor")
    hour: int = Field(ge=0, le=23, default=17)
    day_of_week: int = Field(ge=0, le=6, default=2)  # 0=Monday, 6=Sunday
    month: int = Field(ge=1, le=12, default=10)
    is_holiday: int = Field(ge=0, le=1, default=0)
    temp_celsius: float = Field(default=18.0)
    rain_1h: float = Field(ge=0.0, default=0.0)
    snow_1h: float = Field(ge=0.0, default=0.0)
    clouds_all: float = Field(ge=0.0, le=100.0, default=40.0)
    traffic_lag_1: Optional[float] = Field(default=3500.0)
    traffic_lag_2: Optional[float] = Field(default=3200.0)
    traffic_lag_24: Optional[float] = Field(default=3400.0)


class PredictionResponse(BaseModel):
    model_used: str
    predicted_volume: float
    confidence_interval: Optional[Dict[str, float]] = None
    input_summary: Dict[str, Any]
    timestamp: str


# Classification Schemas
class ClassificationRequest(BaseModel):
    model_name: str = Field(default="Random Forest Classifier")
    hour: int = Field(ge=0, le=23, default=17)
    day_of_week: int = Field(ge=0, le=6, default=2)
    month: int = Field(ge=1, le=12, default=10)
    is_holiday: int = Field(ge=0, le=1, default=0)
    temp_celsius: float = Field(default=18.0)
    rain_1h: float = Field(ge=0.0, default=0.0)
    traffic_lag_1: Optional[float] = Field(default=3500.0)
    traffic_lag_2: Optional[float] = Field(default=3200.0)
    traffic_lag_24: Optional[float] = Field(default=3400.0)


class ClassificationResponse(BaseModel):
    model_used: str
    predicted_category: str
    class_probabilities: Dict[str, float]
    threshold_explanation: str
    input_summary: Dict[str, Any]
    timestamp: str


# Optimization Request
class OptimizationRequest(BaseModel):
    intersection_id: str = Field(default="BLR_SILKBOARD")
    cycle_length: int = Field(ge=60, le=180, default=120)
    demands_vph: Optional[List[float]] = Field(default=[850.0, 260.0, 520.0, 190.0])
    baseline_splits: Optional[List[int]] = Field(default=None)
    population_size: int = Field(ge=10, le=100, default=40)
    generations: int = Field(ge=10, le=100, default=35)
    run_simulation: bool = Field(default=True)


# Route Recommendation Request (Supports both Bengaluru text/coords and legacy node IDs)
class RouteRequest(BaseModel):
    origin: Optional[str] = Field(default=None)
    destination: Optional[str] = Field(default=None)
    origin_lat: Optional[float] = Field(default=None)
    origin_lon: Optional[float] = Field(default=None)
    dest_lat: Optional[float] = Field(default=None)
    dest_lon: Optional[float] = Field(default=None)
    city: str = Field(default="bengaluru")
    # Legacy compatibility fields
    source_id: Optional[str] = Field(default=None)
    destination_id: Optional[str] = Field(default=None)


# Corridor Coordination Request
class CorridorCoordinationRequest(BaseModel):
    cycle_length: int = Field(ge=60, le=180, default=120)
    progression_speed_kmh: float = Field(ge=20.0, le=80.0, default=45.0)
