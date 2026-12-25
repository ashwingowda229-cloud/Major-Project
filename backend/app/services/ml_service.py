"""
Machine Learning Model Service
Loads trained model binaries (.joblib) and executes inference
for traffic volume prediction and congestion classification.
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from typing import Dict, Any, List
from backend.app.config import ML_DIR

MODELS_DIR = ML_DIR / "saved_models"

# In-memory model cache
_LOADED_MODELS: Dict[str, Any] = {}
_METRICS_SUMMARY: Dict[str, Any] = {}


def load_metrics_summary() -> Dict[str, Any]:
    """Loads metrics_summary.json generated during model training."""
    global _METRICS_SUMMARY
    if not _METRICS_SUMMARY:
        summary_path = MODELS_DIR / "metrics_summary.json"
        if summary_path.exists():
            with open(summary_path, "r") as f:
                _METRICS_SUMMARY = json.load(f)
    return _METRICS_SUMMARY


def get_model(model_filename: str):
    """Loads or retrieves cached model binary."""
    if model_filename not in _LOADED_MODELS:
        model_path = MODELS_DIR / model_filename
        if not model_path.exists():
            raise FileNotFoundError(f"Model artifact not found at: {model_path}")
        _LOADED_MODELS[model_filename] = joblib.load(model_path)
    return _LOADED_MODELS[model_filename]


def predict_traffic_volume(
    model_name: str,
    hour: int,
    day_of_week: int,
    month: int,
    is_holiday: int,
    temp_celsius: float,
    rain_1h: float,
    snow_1h: float = 0.0,
    clouds_all: float = 40.0,
    traffic_lag_1: float = 3500.0,
    traffic_lag_2: float = 3200.0,
    traffic_lag_24: float = 3400.0,
) -> Dict[str, Any]:
    """
    Computes continuous traffic volume prediction using selected regression model.
    """
    filename_map = {
        "Linear Regression": "traffic_regressor_lr.joblib",
        "Random Forest Regressor": "traffic_regressor_rf.joblib",
        "XGBoost Regressor": "traffic_regressor_xgb.joblib",
    }
    model_file = filename_map.get(model_name, "traffic_regressor_rf.joblib")
    model = get_model(model_file)

    is_weekend = 1 if day_of_week >= 5 else 0
    is_weekday = 1 - is_weekend
    is_morning_rush = (hour >= 7) and (hour <= 9) and is_weekday
    is_evening_rush = (hour >= 16) and (hour <= 18) and is_weekday
    is_peak_hour = 1 if (is_morning_rush or is_evening_rush) else 0

    # Cyclical encodings
    hour_sin = np.sin(2 * np.pi * hour / 24.0)
    hour_cos = np.cos(2 * np.pi * hour / 24.0)
    day_sin = np.sin(2 * np.pi * day_of_week / 7.0)
    day_cos = np.cos(2 * np.pi * day_of_week / 7.0)
    month_sin = np.sin(2 * np.pi * month / 12.0)
    month_cos = np.cos(2 * np.pi * month / 12.0)

    # Rolling approximations
    rolling_3h = (traffic_lag_1 + traffic_lag_2) / 2.0
    rolling_6h = (traffic_lag_1 + traffic_lag_2 + traffic_lag_24) / 3.0
    rolling_24h = traffic_lag_24

    feature_cols = [
        "hour", "day_of_week", "month", "is_weekend", "is_peak_hour", "is_holiday",
        "hour_sin", "hour_cos", "day_sin", "day_cos", "month_sin", "month_cos",
        "traffic_lag_1", "traffic_lag_2", "traffic_lag_24",
        "rolling_mean_3h", "rolling_mean_6h", "rolling_mean_24h",
        "temp_celsius", "rain_1h", "snow_1h", "clouds_all"
    ]

    feature_values = [
        hour, day_of_week, month, is_weekend, is_peak_hour, is_holiday,
        hour_sin, hour_cos, day_sin, day_cos, month_sin, month_cos,
        traffic_lag_1, traffic_lag_2, traffic_lag_24,
        rolling_3h, rolling_6h, rolling_24h,
        temp_celsius, rain_1h, snow_1h, clouds_all
    ]

    X = pd.DataFrame([feature_values], columns=feature_cols)
    prediction = float(model.predict(X)[0])
    prediction = max(0.0, round(prediction, 1))

    # Confidence range based on model RMSE
    summary = load_metrics_summary()
    rmse = summary.get("regression_benchmarks", {}).get(model_name, {}).get("rmse", 250.0)

    return {
        "model_used": model_name,
        "predicted_volume": prediction,
        "confidence_interval": {
            "lower_bound_95": max(0.0, round(prediction - 1.96 * rmse, 1)),
            "upper_bound_95": round(prediction + 1.96 * rmse, 1),
        },
        "input_features": {
            "hour": hour,
            "day_of_week": day_of_week,
            "month": month,
            "is_peak_hour": is_peak_hour,
            "temp_celsius": temp_celsius,
            "rain_1h": rain_1h,
        },
    }


def classify_congestion_level(
    model_name: str,
    hour: int,
    day_of_week: int,
    month: int,
    is_holiday: int,
    temp_celsius: float,
    rain_1h: float,
    traffic_lag_1: float = 3500.0,
    traffic_lag_2: float = 3200.0,
    traffic_lag_24: float = 3400.0,
) -> Dict[str, Any]:
    """
    Classifies traffic into 3 discrete categories: Low Traffic, Medium Traffic, High Traffic.
    """
    filename_map = {
        "Random Forest Classifier": "traffic_classifier_rf.joblib",
        "XGBoost Classifier": "traffic_classifier_xgb.joblib",
    }
    model_file = filename_map.get(model_name, "traffic_classifier_rf.joblib")
    model = get_model(model_file)

    is_weekend = 1 if day_of_week >= 5 else 0
    is_weekday = 1 - is_weekend
    is_morning_rush = (hour >= 7) and (hour <= 9) and is_weekday
    is_evening_rush = (hour >= 16) and (hour <= 18) and is_weekday
    is_peak_hour = 1 if (is_morning_rush or is_evening_rush) else 0

    hour_sin = np.sin(2 * np.pi * hour / 24.0)
    hour_cos = np.cos(2 * np.pi * hour / 24.0)
    day_sin = np.sin(2 * np.pi * day_of_week / 7.0)
    day_cos = np.cos(2 * np.pi * day_of_week / 7.0)
    month_sin = np.sin(2 * np.pi * month / 12.0)
    month_cos = np.cos(2 * np.pi * month / 12.0)

    rolling_3h = (traffic_lag_1 + traffic_lag_2) / 2.0
    rolling_6h = (traffic_lag_1 + traffic_lag_2 + traffic_lag_24) / 3.0
    rolling_24h = traffic_lag_24

    feature_cols = [
        "hour", "day_of_week", "month", "is_weekend", "is_peak_hour", "is_holiday",
        "hour_sin", "hour_cos", "day_sin", "day_cos", "month_sin", "month_cos",
        "traffic_lag_1", "traffic_lag_2", "traffic_lag_24",
        "rolling_mean_3h", "rolling_mean_6h", "rolling_mean_24h",
        "temp_celsius", "rain_1h", "snow_1h", "clouds_all"
    ]

    feature_values = [
        hour, day_of_week, month, is_weekend, is_peak_hour, is_holiday,
        hour_sin, hour_cos, day_sin, day_cos, month_sin, month_cos,
        traffic_lag_1, traffic_lag_2, traffic_lag_24,
        rolling_3h, rolling_6h, rolling_24h,
        temp_celsius, rain_1h, 0.0, 40.0
    ]

    X = pd.DataFrame([feature_values], columns=feature_cols)
    class_idx = int(model.predict(X)[0])
    probabilities = model.predict_proba(X)[0]

    categories = ["Low Traffic", "Medium Traffic", "High Traffic"]
    predicted_cat = categories[class_idx]

    prob_dict = {
        "Low Traffic": round(float(probabilities[0]), 3),
        "Medium Traffic": round(float(probabilities[1]), 3),
        "High Traffic": round(float(probabilities[2]), 3),
    }

    summary = load_metrics_summary()
    thresholds = summary.get("metadata", {}).get("congestion_thresholds", {"low_medium_q1": 2256.0, "medium_high_q2": 4594.0})

    explanation = (
        f"Categories derived strictly from training data quantiles: "
        f"Low (< {thresholds.get('low_medium_q1')} veh/h), "
        f"Medium ({thresholds.get('low_medium_q1')} - {thresholds.get('medium_high_q2')} veh/h), "
        f"High (>= {thresholds.get('medium_high_q2')} veh/h). "
        f"Classification is relative to urban corridor capacity."
    )

    return {
        "model_used": model_name,
        "predicted_category": predicted_cat,
        "class_probabilities": prob_dict,
        "threshold_explanation": explanation,
        "input_summary": {
            "hour": hour,
            "day_of_week": day_of_week,
            "month": month,
            "is_peak_hour": is_peak_hour,
        },
    }
