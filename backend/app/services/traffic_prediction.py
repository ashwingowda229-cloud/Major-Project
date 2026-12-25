"""
Bengaluru 15 / 30 / 60-Minute Traffic Forecasting & Historical UCI Benchmark Service
Combines:
1. Real/demonstration current road observations from traffic_data_service.
2. Live Open-Meteo Bengaluru weather capacity/speed modifiers.
3. Trained Bengaluru horizon models IF genuinely validated on real live data,
   OR an explicitly labelled UNVALIDATED short-horizon diurnal projection until
   real Bengaluru observations accumulate.
4. Preserved UCI Metro historical benchmarks (explicitly separated from Bengaluru).
"""

import json
import math
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional
import joblib
import pandas as pd
from sqlalchemy.orm import Session

from backend.app.config import ML_DIR
from backend.app.models.db_models import TrafficPredictionHorizon
from backend.app.services.city_registry import get_city_info
from backend.app.services.traffic_data_service import get_live_traffic_for_city, get_road_details
from backend.app.services.traffic_provider import classify_speed_ratio
from backend.app.services.weather_service import get_weather_data
from backend.app.services.ml_service import load_metrics_summary

MODELS_DIR = ML_DIR / "saved_models"
BLR_SUMMARY_PATH = MODELS_DIR / "bengaluru_metrics_summary.json"


def load_bengaluru_validation_status() -> Dict[str, Any]:
    """Loads real Bengaluru model evaluation summary without inventing metrics."""
    if BLR_SUMMARY_PATH.exists():
        with open(BLR_SUMMARY_PATH, "r") as f:
            return json.load(f)
    return {
        "city": "bengaluru",
        "validated": False,
        "status": "NOT_YET_EVALUATED",
        "verified_live_records_found": 0,
        "minimum_required_records": 100,
        "message": (
            "Bengaluru-specific 15/30/60-min ML models have not yet accumulated "
            "sufficient verified live probe observations (>=100). Horizon predictions below "
            "are explicitly marked as Unvalidated Diurnal/Weather Projections."
        ),
        "horizons": {},
    }


def _diurnal_rush_multiplier(hour_ist: float) -> float:
    """Smooth bimodal urban commuter intensity factor for unvalidated baseline projection."""
    morning_peak = math.exp(-0.5 * ((hour_ist - 9.25) / 1.4) ** 2)
    evening_peak = math.exp(-0.5 * ((hour_ist - 18.25) / 1.6) ** 2)
    return 0.65 * morning_peak + 0.78 * evening_peak


def predict_road_horizons(
    road_id: Optional[str] = None,
    city_id: str = "bengaluru",
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    """
    Generates 15-, 30-, and 60-minute predictions for a specified Bengaluru road
    (or city-wide summary across monitored corridors if road_id is omitted).
    Clearly distinguishes Live vs Demonstration observations and Validated ML vs Unvalidated Baseline.
    """
    city = get_city_info(city_id)
    blr_status = load_bengaluru_validation_status()
    uci_summary = load_metrics_summary()
    weather = get_weather_data(city["latitude"], city["longitude"])
    weather_speed_penalty = 1.0 - (weather.get("traffic_impact", {}).get("speed_reduction_percent", 0.0) / 100.0)

    if city["city_id"] != "bengaluru":
        return {
            "city": city,
            "validated_for_city": False,
            "validation_summary": {
                "status": "UNAVAILABLE_FOR_EXPANSION_CITY",
                "message": f"Forecasting is not yet calibrated for {city['name']}. Bengaluru is the Phase 1 validated pilot.",
            },
            "predictions": [],
            "uci_historical_benchmark": uci_summary.get("regression_benchmarks", {}),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

    snapshot = get_live_traffic_for_city(city_id="bengaluru", db=db)
    target_roads = []
    if road_id:
        detail = get_road_details(road_id=road_id, city_id="bengaluru", db=db)
        if not detail:
            raise ValueError(f"Road ID '{road_id}' not found in Bengaluru corridor registry.")
        target_roads = [detail]
    else:
        target_roads = [r for r in snapshot["roads"] if r["current_speed_kmh"] is not None][:6]

    now_utc = datetime.now(timezone.utc)
    now_ist = now_utc + timedelta(hours=5, minutes=30)
    horizons_min = [15, 30, 60]

    predictions_out = []
    for road in target_roads:
        curr_spd = road.get("current_speed_kmh")
        ff_spd = road.get("free_flow_speed_kmh")
        horizon_items = []

        for mins in horizons_min:
            target_utc = now_utc + timedelta(minutes=mins)
            target_ist = now_ist + timedelta(minutes=mins)
            model_file = MODELS_DIR / f"bengaluru_horizon_{mins}m.joblib"

            if curr_spd is None or ff_spd is None:
                horizon_items.append({
                    "horizon_minutes": mins,
                    "target_time_utc": target_utc.isoformat(),
                    "target_time_ist": target_ist.strftime("%Y-%m-%d %H:%M IST"),
                    "predicted_speed_kmh": None,
                    "predicted_congestion": "UNAVAILABLE",
                    "predicted_label": "Prediction Unavailable (No Current Speed Observation)",
                    "color_code": "#9ca3af",
                    "model_name": "Unavailable",
                    "is_validated": False,
                })
                continue

            if blr_status.get("validated") and model_file.exists():
                model = joblib.load(model_file)
                hr = target_ist.hour
                dow = target_ist.weekday()
                x_df = pd.DataFrame([{
                    "current_speed_kmh": curr_spd,
                    "free_flow_speed_kmh": ff_spd,
                    "hour": hr,
                    "day_of_week": dow,
                    "is_weekend": int(dow >= 5),
                    "hour_sin": math.sin(2 * math.pi * hr / 24.0),
                    "hour_cos": math.cos(2 * math.pi * hr / 24.0),
                    "speed_lag_1": curr_spd,
                    "speed_lag_2": curr_spd,
                    "rolling_mean_4": curr_spd,
                }])
                pred_spd = round(max(5.0, min(ff_spd, float(model.predict(x_df)[0]))), 1)
                model_label = blr_status.get("horizons", {}).get(f"{mins}m", {}).get("selected_model", "Bengaluru ML Regressor")
                is_val = True
            else:
                # Explicitly labelled Unvalidated Baseline Diurnal + Weather Projection
                curr_hr_dec = now_ist.hour + now_ist.minute / 60.0
                tgt_hr_dec = target_ist.hour + target_ist.minute / 60.0
                d_curr = _diurnal_rush_multiplier(curr_hr_dec)
                d_tgt = _diurnal_rush_multiplier(tgt_hr_dec)
                # Shift current observed speed smoothly according to diurnal delta + weather
                shift_factor = max(0.65, min(1.30, (1.0 - 0.35 * (d_tgt - d_curr)) * weather_speed_penalty))
                pred_spd = round(max(8.0, min(ff_spd, curr_spd * shift_factor)), 1)
                model_label = "Unvalidated Diurnal & Weather Baseline Projection (Not Bengaluru ML-Trained)"
                is_val = False

            cls = classify_speed_ratio(pred_spd, ff_spd)
            horizon_items.append({
                "horizon_minutes": mins,
                "target_time_utc": target_utc.isoformat(),
                "target_time_ist": target_ist.strftime("%Y-%m-%d %H:%M IST"),
                "predicted_speed_kmh": pred_spd,
                "predicted_congestion": cls["congestion_level"],
                "predicted_label": cls["congestion_label"],
                "color_code": cls["color_code"],
                "model_name": model_label,
                "is_validated": is_val,
            })

            if db is not None:
                db.add(TrafficPredictionHorizon(
                    city_id="bengaluru",
                    road_id=road["road_id"],
                    horizon_minutes=mins,
                    model_name=model_label,
                    predicted_speed_kmh=pred_spd,
                    predicted_volume=None,
                    predicted_congestion=cls["congestion_level"],
                    confidence_note="Validated Bengaluru ML" if is_val else "Unvalidated baseline projection (insufficient live probe history)",
                    target_time=target_utc,
                ))

        predictions_out.append({
            "road_id": road["road_id"],
            "road_name": road["road_name"],
            "area_name": road["area_name"],
            "current_observation": {
                "speed_kmh": curr_spd,
                "free_flow_speed_kmh": ff_spd,
                "congestion_level": road.get("congestion_level"),
                "color_code": road.get("color_code"),
                "is_live": road.get("is_live", False),
                "is_demonstration": road.get("is_demonstration", True),
                "data_source": road.get("data_source"),
                "observed_at": road.get("observed_at"),
            },
            "weather_context": {
                "condition": weather.get("condition"),
                "temperature_celsius": weather.get("temperature_celsius"),
                "precipitation_mm": weather.get("precipitation_mm"),
                "speed_reduction_percent": weather.get("traffic_impact", {}).get("speed_reduction_percent", 0.0),
                "source": weather.get("source"),
            },
            "horizons": horizon_items,
        })

    if db is not None:
        db.commit()

    return {
        "city": city,
        "validated_for_city": bool(blr_status.get("validated", False)),
        "validation_summary": blr_status,
        "observation_mode": snapshot["mode"],
        "is_live": snapshot["is_live"],
        "is_demonstration": snapshot["is_demonstration"],
        "data_source": snapshot["data_source"],
        "generated_at": now_utc.isoformat(),
        "predictions": predictions_out,
        "uci_historical_benchmark": {
            "note": "Preserved UCI Metro Interstate I-94 (Minnesota) historical models — NOT validated for Bengaluru.",
            "dataset": uci_summary.get("metadata", {}).get("dataset"),
            "regression_benchmarks": uci_summary.get("regression_benchmarks", {}),
            "classification_benchmarks": uci_summary.get("classification_benchmarks", {}),
        },
    }
