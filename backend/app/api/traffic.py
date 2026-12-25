"""
Traffic Dataset, Preprocessing, Prediction & Classification API Endpoints.
"""

import os
import shutil
import json
from datetime import datetime, timezone
from typing import Annotated, Optional
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.orm import Session
import pandas as pd

from backend.app.database import get_db
from backend.app.config import ML_DIR, DEFAULT_CITY
from backend.app.models.db_models import (
    UploadedDataset,
    DatasetProcessingHistory,
    PredictionHistory,
    ClassificationHistory,
)
from backend.app.schemas.schemas import (
    PredictionRequest,
    ClassificationRequest,
)
from backend.app.services.ml_service import predict_traffic_volume, classify_congestion_level
from backend.app.services.traffic_data_service import (
    get_live_traffic_for_city,
    get_traffic_by_area,
    get_road_details,
)
from backend.app.services.geocoding_service import search_locations
from backend.app.services.traffic_prediction import predict_road_horizons
from ml.scripts.preprocess import preprocess_metro_dataset
from ml.scripts.feature_engineering import engineer_features

router = APIRouter(prefix="/api/traffic", tags=["Traffic & Machine Learning"])


@router.get("/live")
def get_live_traffic(
    city: Annotated[str, Query(description="City ID (e.g. bengaluru, mumbai, delhi)")] = DEFAULT_CITY,
    refresh: Annotated[bool, Query(description="Force bypass short-term snapshot cache")] = False,
    db: Session = Depends(get_db),
):
    """Retrieves live or explicitly labelled demonstration traffic across city corridors."""
    try:
        return get_live_traffic_for_city(city_id=city, db=db, force_refresh=refresh)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve traffic snapshot: {exc}")


@router.get("/area")
def get_area_traffic(
    q: Annotated[Optional[str], Query(description="Area, road, or locality name")] = None,
    lat: Annotated[Optional[float], Query(description="Center latitude")] = None,
    lon: Annotated[Optional[float], Query(description="Center longitude")] = None,
    radius_km: Annotated[float, Query(ge=0.5, le=50.0)] = 5.0,
    city: Annotated[str, Query()] = DEFAULT_CITY,
    db: Session = Depends(get_db),
):
    """Retrieves traffic information filtered by area name or coordinate radius."""
    try:
        return get_traffic_by_area(
            area_query=q,
            lat=lat,
            lon=lon,
            radius_km=radius_km,
            city_id=city,
            db=db,
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))


@router.get("/search")
def search_traffic_locations(
    q: Annotated[str, Query(description="Street, junction, area, or landmark query")] = "",
    city: Annotated[str, Query()] = DEFAULT_CITY,
    limit: Annotated[int, Query(ge=1, le=20)] = 8,
):
    """Searches streets, junctions, areas, and landmarks via provider/curated/OSM geocoding."""
    try:
        return search_locations(query=q, city_id=city, limit=limit)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))


@router.get("/road/{road_id}")
def get_single_road_traffic(
    road_id: str,
    city: Annotated[str, Query()] = DEFAULT_CITY,
    db: Session = Depends(get_db),
):
    """Retrieves individual road segment traffic status, speed, and recent observations."""
    try:
        detail = get_road_details(road_id=road_id, city_id=city, db=db)
        if not detail:
            raise HTTPException(status_code=404, detail=f"Road '{road_id}' not found in {city}.")
        return detail
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))


@router.get("/predict")
def get_horizon_predictions(
    road_id: Annotated[Optional[str], Query(description="Optional road_id to forecast")] = None,
    city: Annotated[str, Query()] = DEFAULT_CITY,
    db: Session = Depends(get_db),
):
    """
    Retrieves 15-, 30-, and 60-minute traffic speed & congestion forecasts alongside
    current observed data and explicit Bengaluru validation status.
    """
    try:
        return predict_road_horizons(road_id=road_id, city_id=city, db=db)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Forecasting error: {exc}")


@router.get("/datasets")
def list_datasets(db: Session = Depends(get_db)):
    """Lists all managed and uploaded datasets."""
    datasets = db.query(UploadedDataset).all()
    # If empty, return system default dataset info
    raw_path = ML_DIR / "datasets" / "raw" / "metro_interstate_traffic_volume.csv"
    processed_path = ML_DIR / "datasets" / "processed" / "metro_traffic_clean.csv"
    features_path = ML_DIR / "datasets" / "processed" / "metro_traffic_features.csv"
    intersection_path = ML_DIR / "datasets" / "processed" / "intersection_traffic_data.csv"

    system_datasets = [
        {
            "id": 1,
            "filename": "metro_interstate_traffic_volume.csv",
            "type": "Primary Real Dataset (UCI)",
            "row_count": 48204 if raw_path.exists() else 0,
            "col_count": 9,
            "status": "RAW",
            "description": "UCI Metro Interstate Traffic Volume dataset with hourly volume, weather, and holidays.",
        },
        {
            "id": 2,
            "filename": "metro_traffic_clean.csv",
            "type": "Preprocessed Analytical Dataset",
            "row_count": 40575 if processed_path.exists() else 0,
            "col_count": 11,
            "status": "CLEANED",
            "description": "Cleaned dataset with imputed sensor faults, Celsius conversion, and hourly deduplication.",
        },
        {
            "id": 3,
            "filename": "metro_traffic_features.csv",
            "type": "Feature-Engineered ML Dataset",
            "row_count": 40551 if features_path.exists() else 0,
            "col_count": 24,
            "status": "ENGINEERED",
            "description": "Chronological lags (t-1, t-2, t-24), rolling averages (3h, 6h, 24h), and cyclical sin/cos features.",
        },
        {
            "id": 4,
            "filename": "intersection_traffic_data.csv",
            "type": "Corridor Simulation Benchmark",
            "row_count": 8640 if intersection_path.exists() else 0,
            "col_count": 18,
            "status": "SIMULATED_BENCHMARK",
            "description": "Multi-approach intersection vehicle arrival counts, turning splits, queues, and delays.",
        },
    ]
    return {"datasets": system_datasets, "custom_uploads": datasets}


@router.post("/upload")
async def upload_dataset(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Uploads a user CSV dataset, calculates metadata and saves it."""
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    upload_folder = ML_DIR / "datasets" / "raw"
    file_path = upload_folder / f"user_{int(datetime.now(timezone.utc).timestamp())}_{file.filename}"

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        df = pd.read_csv(file_path)
        row_count, col_count = df.shape
        file_size_kb = round(os.path.getsize(file_path) / 1024.0, 1)

        db_entry = UploadedDataset(
            filename=file.filename,
            file_path=str(file_path),
            row_count=row_count,
            col_count=col_count,
            file_size_kb=file_size_kb,
            status="UPLOADED",
            description=f"User uploaded traffic dataset with {col_count} columns."
        )
        db.add(db_entry)
        db.commit()
        db.refresh(db_entry)

        return {
            "message": "Dataset uploaded successfully.",
            "id": db_entry.id,
            "filename": file.filename,
            "rows": row_count,
            "columns": col_count,
            "column_names": df.columns.tolist()[:15],
            "file_size_kb": file_size_kb,
        }
    except Exception as e:
        if file_path.exists():
            os.remove(file_path)
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {str(e)}")


@router.post("/preprocess")
def trigger_preprocessing(db: Session = Depends(get_db)):
    """Runs the data cleaning and deduplication pipeline on the dataset."""
    try:
        df_clean = preprocess_metro_dataset()
        log_entry = DatasetProcessingHistory(
            dataset_name="metro_interstate_traffic_volume.csv",
            operation="Preprocessing & Sensor Outlier Imputation",
            records_in=48204,
            records_out=len(df_clean),
            details="Fixed 0 Kelvin faults, removed rain sensor spikes >100mm/h, merged hourly duplicates.",
        )
        db.add(log_entry)
        db.commit()
        return {
            "status": "success",
            "message": "Dataset cleaned successfully.",
            "records_processed": len(df_clean),
            "date_range": {
                "start": str(df_clean["date_time"].min()),
                "end": str(df_clean["date_time"].max()),
            },
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Preprocessing failed: {str(e)}")


@router.post("/feature-engineering")
def trigger_feature_engineering(db: Session = Depends(get_db)):
    """Runs chronological feature engineering (temporal, cyclical, lags, rolling stats)."""
    try:
        df_feat = engineer_features()
        log_entry = DatasetProcessingHistory(
            dataset_name="metro_traffic_clean.csv",
            operation="Feature Engineering",
            records_in=40575,
            records_out=len(df_feat),
            details="Generated lags (t-1, t-2, t-24), rolling means (3h, 6h, 24h), cyclical sin/cos encodings.",
        )
        db.add(log_entry)
        db.commit()
        return {
            "status": "success",
            "message": "Features engineered successfully without future leakage.",
            "features_created": len(df_feat.columns),
            "feature_list": df_feat.columns.tolist(),
            "total_records": len(df_feat),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Feature engineering failed: {str(e)}")


@router.post("/predict")
def predict_traffic(req: PredictionRequest, db: Session = Depends(get_db)):
    """Predicts continuous traffic volume using trained models."""
    try:
        res = predict_traffic_volume(
            model_name=req.model_name,
            hour=req.hour,
            day_of_week=req.day_of_week,
            month=req.month,
            is_holiday=req.is_holiday,
            temp_celsius=req.temp_celsius,
            rain_1h=req.rain_1h,
            snow_1h=req.snow_1h,
            clouds_all=req.clouds_all,
            traffic_lag_1=req.traffic_lag_1 or 3500.0,
            traffic_lag_2=req.traffic_lag_2 or 3200.0,
            traffic_lag_24=req.traffic_lag_24 or 3400.0,
        )

        # Save to database history
        history_entry = PredictionHistory(
            model_name=req.model_name,
            hour=req.hour,
            day_of_week=req.day_of_week,
            temp_celsius=req.temp_celsius,
            rain_1h=req.rain_1h,
            predicted_volume=res["predicted_volume"],
            inputs_json=json.dumps(req.model_dump()),
        )
        db.add(history_entry)
        db.commit()

        res["timestamp"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")


@router.post("/classify")
def classify_traffic(req: ClassificationRequest, db: Session = Depends(get_db)):
    """Classifies traffic into Low, Medium, or High congestion tiers."""
    try:
        res = classify_congestion_level(
            model_name=req.model_name,
            hour=req.hour,
            day_of_week=req.day_of_week,
            month=req.month,
            is_holiday=req.is_holiday,
            temp_celsius=req.temp_celsius,
            rain_1h=req.rain_1h,
            traffic_lag_1=req.traffic_lag_1 or 3500.0,
            traffic_lag_2=req.traffic_lag_2 or 3200.0,
            traffic_lag_24=req.traffic_lag_24 or 3400.0,
        )

        # Save to database history
        history_entry = ClassificationHistory(
            model_name=req.model_name,
            hour=req.hour,
            predicted_category=res["predicted_category"],
            confidence=max(res["class_probabilities"].values()),
            inputs_json=json.dumps(req.model_dump()),
        )
        db.add(history_entry)
        db.commit()

        res["timestamp"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Classification error: {str(e)}")


@router.get("/prediction-history")
def get_prediction_history(limit: int = 50, db: Session = Depends(get_db)):
    """Retrieves recent prediction records from the database."""
    records = db.query(PredictionHistory).order_by(PredictionHistory.created_at.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "model_name": r.model_name,
            "hour": r.hour,
            "day_of_week": r.day_of_week,
            "temp_celsius": r.temp_celsius,
            "rain_1h": r.rain_1h,
            "predicted_volume": r.predicted_volume,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
        }
        for r in records
    ]


@router.get("/classification-history")
def get_classification_history(limit: int = 50, db: Session = Depends(get_db)):
    """Retrieves recent classification records from the database."""
    records = db.query(ClassificationHistory).order_by(ClassificationHistory.created_at.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "model_name": r.model_name,
            "hour": r.hour,
            "predicted_category": r.predicted_category,
            "confidence": r.confidence,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
        }
        for r in records
    ]
