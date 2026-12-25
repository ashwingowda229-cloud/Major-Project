"""
Machine Learning-Based Traffic Flow Optimization in Smart Cities
Module 2: Feature Engineering Pipeline
Constructs temporal, cyclical, lagged, and rolling window features strictly
derived from historical chronological data to prevent future lookahead leakage.
"""

import os
import numpy as np
import pandas as pd


def engineer_features(
    clean_csv: str = "ml/datasets/processed/metro_traffic_clean.csv",
    output_csv: str = "ml/datasets/processed/metro_traffic_features.csv",
) -> pd.DataFrame:
    print(f"Reading cleaned traffic data from: {clean_csv}")
    df = pd.read_csv(clean_csv)

    # Ensure chronological order
    df["date_time"] = pd.to_datetime(df["date_time"])
    df = df.sort_values("date_time").reset_index(drop=True)

    # 1. Temporal Features
    df["hour"] = df["date_time"].dt.hour
    df["day_of_week"] = df["date_time"].dt.dayofweek
    df["month"] = df["date_time"].dt.month
    df["day_of_month"] = df["date_time"].dt.day
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)

    # Rush hour indicator: Weekday morning 07:00-09:00 and evening 16:00-18:00
    is_weekday = df["is_weekend"] == 0
    is_morning_rush = (df["hour"] >= 7) & (df["hour"] <= 9) & is_weekday
    is_evening_rush = (df["hour"] >= 16) & (df["hour"] <= 18) & is_weekday
    df["is_peak_hour"] = (is_morning_rush | is_evening_rush).astype(int)

    # 2. Cyclical Features (Sine / Cosine transforms)
    # Hour of day (24-hour cycle)
    df["hour_sin"] = np.sin(2 * np.pi * df["hour"] / 24.0)
    df["hour_cos"] = np.cos(2 * np.pi * df["hour"] / 24.0)

    # Day of week (7-day cycle)
    df["day_sin"] = np.sin(2 * np.pi * df["day_of_week"] / 7.0)
    df["day_cos"] = np.cos(2 * np.pi * df["day_of_week"] / 7.0)

    # Month of year (12-month cycle)
    df["month_sin"] = np.sin(2 * np.pi * df["month"] / 12.0)
    df["month_cos"] = np.cos(2 * np.pi * df["month"] / 12.0)

    # 3. Historical Lag Features
    # Shifted values ensure NO lookahead into current or future time step
    df["traffic_lag_1"] = df["traffic_volume"].shift(1)
    df["traffic_lag_2"] = df["traffic_volume"].shift(2)
    df["traffic_lag_24"] = df["traffic_volume"].shift(24)

    # 4. Rolling Window Statistical Features
    # Calculated on shifted series so that current step is strictly excluded
    shifted_volume = df["traffic_volume"].shift(1)
    df["rolling_mean_3h"] = shifted_volume.rolling(window=3, min_periods=1).mean().round(2)
    df["rolling_mean_6h"] = shifted_volume.rolling(window=6, min_periods=1).mean().round(2)
    df["rolling_mean_24h"] = shifted_volume.rolling(window=24, min_periods=1).mean().round(2)

    # 5. Weather Features
    # Ensure rain, snow, clouds, and temp are scaled/numeric
    if "temp_celsius" not in df.columns:
        df["temp_celsius"] = np.round(df["temp"] - 273.15, 2)

    # Drop early rows where 24h lag/rolling values are not available
    initial_len = len(df)
    df_engineered = df.dropna(subset=["traffic_lag_24", "rolling_mean_24h"]).reset_index(drop=True)
    dropped = initial_len - len(df_engineered)
    print(f"Dropped {dropped} initial warm-up rows with missing lag-24 values.")
    print(f"Final feature-engineered rows: {len(df_engineered)}")

    # Summary of columns
    feature_cols = [
        "date_time", "traffic_volume",
        "hour", "day_of_week", "month", "is_weekend", "is_peak_hour", "is_holiday",
        "hour_sin", "hour_cos", "day_sin", "day_cos", "month_sin", "month_cos",
        "traffic_lag_1", "traffic_lag_2", "traffic_lag_24",
        "rolling_mean_3h", "rolling_mean_6h", "rolling_mean_24h",
        "temp_celsius", "rain_1h", "snow_1h", "clouds_all"
    ]
    df_engineered = df_engineered[feature_cols]

    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    df_engineered.to_csv(output_csv, index=False)
    print(f"Saved feature dataset with {len(df_engineered.columns)} columns to {output_csv}")

    return df_engineered


if __name__ == "__main__":
    engineer_features()
