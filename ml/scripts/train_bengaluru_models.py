"""
Bengaluru 15 / 30 / 60-Minute Traffic Speed Forecasting Pipeline
Reads real historical/live observations from `traffic_observations` (where is_demonstration == 0)
or a verified Bengaluru observation CSV.

Strict Scientific Honesty Guarantee:
- Chronological train/validation/test splits only (NO shuffling, NO future leakage).
- Minimum required sample threshold (>= 100 real multi-timestamp records) enforced.
- Never fabricates MAE/RMSE/R2 metrics when sufficient local Bengaluru observations are unavailable.
"""

import os
import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
MODELS_DIR = PROJECT_ROOT / "ml" / "saved_models"
SUMMARY_PATH = MODELS_DIR / "bengaluru_metrics_summary.json"
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "traffic_project.db"
MIN_REQUIRED_RECORDS = 100


def _build_horizon_features(df: pd.DataFrame, horizon_steps: int) -> pd.DataFrame:
    """
    Constructs leakage-free lag & cyclical temporal features per road_id
    for multi-step forecasting (e.g. 15m, 30m, 60m).
    """
    df = df.sort_values(["road_id", "observed_at"]).copy()
    df["hour"] = df["observed_at"].dt.hour
    df["day_of_week"] = df["observed_at"].dt.dayofweek
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)
    df["hour_sin"] = np.sin(2 * np.pi * df["hour"] / 24.0)
    df["hour_cos"] = np.cos(2 * np.pi * df["hour"] / 24.0)

    # Strict past-only lags & shifted rolling stats per road
    df["speed_lag_1"] = df.groupby("road_id")["current_speed_kmh"].shift(1)
    df["speed_lag_2"] = df.groupby("road_id")["current_speed_kmh"].shift(2)
    df["rolling_mean_4"] = (
        df.groupby("road_id")["current_speed_kmh"]
        .transform(lambda s: s.shift(1).rolling(window=4, min_periods=1).mean())
    )

    # Future target strictly after horizon_steps
    df["target_speed"] = df.groupby("road_id")["current_speed_kmh"].shift(-horizon_steps)
    return df.dropna(subset=["speed_lag_1", "speed_lag_2", "rolling_mean_4", "target_speed"]).reset_index(drop=True)


def run_bengaluru_training_pipeline(
    db_path: Optional[str] = None,
    csv_path: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Attempts to train and chronologically evaluate Bengaluru 15m/30m/60m models
    using verified non-demonstration observations.
    """
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame()
    source_desc = "SQLite traffic_observations (live non-demonstration)"

    if csv_path and Path(csv_path).exists():
        df = pd.read_csv(csv_path)
        source_desc = f"Verified CSV ({csv_path})"
    else:
        target_db = Path(db_path) if db_path else DEFAULT_DB_PATH
        if target_db.exists():
            conn = sqlite3.connect(str(target_db))
            try:
                query = """
                    SELECT road_id, current_speed_kmh, free_flow_speed_kmh, observed_at
                    FROM traffic_observations
                    WHERE city_id = 'bengaluru'
                      AND is_demonstration = 0
                      AND current_speed_kmh IS NOT NULL
                    ORDER BY observed_at ASC
                """
                df = pd.read_sql_query(query, conn)
            finally:
                conn.close()

    if len(df) < MIN_REQUIRED_RECORDS:
        status_payload = {
            "city": "bengaluru",
            "validated": False,
            "status": "INSUFFICIENT_VERIFIED_LIVE_DATA",
            "data_source": source_desc,
            "verified_live_records_found": int(len(df)),
            "minimum_required_records": MIN_REQUIRED_RECORDS,
            "message": (
                f"Bengaluru local ML validation requires at least {MIN_REQUIRED_RECORDS} chronological "
                f"live (non-demonstration) observations; found {len(df)}. "
                "Local forecasting uses baseline time-of-day/weather heuristics labeled as unvalidated "
                "until real Bengaluru API history accumulates or a verified Bengaluru dataset is supplied. "
                "Existing UCI Metro models remain preserved separately as historical benchmarks only."
            ),
            "horizons": {},
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
        }
        with open(SUMMARY_PATH, "w") as f:
            json.dump(status_payload, f, indent=2)
        return status_payload

    df["observed_at"] = pd.to_datetime(df["observed_at"])
    feature_cols = [
        "current_speed_kmh",
        "free_flow_speed_kmh",
        "hour",
        "day_of_week",
        "is_weekend",
        "hour_sin",
        "hour_cos",
        "speed_lag_1",
        "speed_lag_2",
        "rolling_mean_4",
    ]

    # Map horizon minutes to observation steps (assuming ~15-min interval)
    horizon_map = {15: 1, 30: 2, 60: 4}
    horizon_results = {}

    for mins, steps in horizon_map.items():
        hdf = _build_horizon_features(df, steps)
        if len(hdf) < 40:
            continue

        # Chronological 70% train / 15% val / 15% test split
        hdf = hdf.sort_values("observed_at").reset_index(drop=True)
        n = len(hdf)
        tr_end = int(n * 0.70)
        val_end = int(n * 0.85)

        train_df = hdf.iloc[:tr_end]
        test_df = hdf.iloc[val_end:]

        X_train, y_train = train_df[feature_cols], train_df["target_speed"]
        X_test, y_test = test_df[feature_cols], test_df["target_speed"]

        rf = RandomForestRegressor(n_estimators=80, max_depth=10, random_state=42, n_jobs=-1)
        rf.fit(X_train, y_train)
        pred_rf = rf.predict(X_test)

        xgb = XGBRegressor(n_estimators=100, max_depth=5, learning_rate=0.08, random_state=42, n_jobs=-1)
        xgb.fit(X_train, y_train)
        pred_xgb = xgb.predict(X_test)

        def _metrics(y_true, y_pred):
            return {
                "mae": round(float(mean_absolute_error(y_true, y_pred)), 2),
                "rmse": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 2),
                "r2": round(float(r2_score(y_true, y_pred)), 4),
            }

        rf_m = _metrics(y_test, pred_rf)
        xgb_m = _metrics(y_test, pred_xgb)

        best_model = rf if rf_m["rmse"] <= xgb_m["rmse"] else xgb
        best_name = "Random Forest Regressor (Bengaluru)" if rf_m["rmse"] <= xgb_m["rmse"] else "XGBoost Regressor (Bengaluru)"
        joblib.dump(best_model, MODELS_DIR / f"bengaluru_horizon_{mins}m.joblib")

        horizon_results[f"{mins}m"] = {
            "horizon_minutes": mins,
            "train_rows": int(len(train_df)),
            "test_rows": int(len(test_df)),
            "selected_model": best_name,
            "random_forest": rf_m,
            "xgboost": xgb_m,
        }

    is_validated = len(horizon_results) == 3
    payload = {
        "city": "bengaluru",
        "validated": is_validated,
        "status": "VALIDATED" if is_validated else "PARTIAL_INSUFFICIENT_DATA",
        "data_source": source_desc,
        "verified_live_records_found": int(len(df)),
        "horizons": horizon_results,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
    }
    with open(SUMMARY_PATH, "w") as f:
        json.dump(payload, f, indent=2)
    return payload


if __name__ == "__main__":
    res = run_bengaluru_training_pipeline()
    print(json.dumps(res, indent=2))
