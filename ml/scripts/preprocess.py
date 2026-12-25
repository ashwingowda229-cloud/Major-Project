"""
Machine Learning-Based Traffic Flow Optimization in Smart Cities
Module 1: Dataset Preprocessing Pipeline
Cleans raw traffic datasets, handles outliers, deduplicates timestamps,
and saves clean analytical tables.
"""

import os
import numpy as np
import pandas as pd


def preprocess_metro_dataset(
    raw_path: str = "ml/datasets/raw/metro_interstate_traffic_volume.csv",
    output_path: str = "ml/datasets/processed/metro_traffic_clean.csv",
) -> pd.DataFrame:
    """
    Cleans the UCI Metro Interstate Traffic Volume Dataset:
    1. Parse and sort timestamps chronologically.
    2. Impute/format holidays ('None' for regular days).
    3. Remove sensor error outliers:
       - Temperature: 0 Kelvin outliers replaced with seasonal median.
       - Rain: 9831mm sensor error capped.
    4. Deduplicate timestamps by averaging traffic/weather values logged within the same hour.
    5. Save processed CSV for feature engineering and ML training.
    """
    print(f"Loading raw dataset from {raw_path}...")
    if not os.path.exists(raw_path):
        raise FileNotFoundError(f"Raw dataset file not found at {raw_path}")

    df = pd.read_csv(raw_path)
    initial_rows = len(df)
    print(f"Initial raw rows: {initial_rows}")

    # 1. Parse date_time
    df["date_time"] = pd.to_datetime(df["date_time"], errors="coerce")
    df = df.dropna(subset=["date_time"]).sort_values("date_time").reset_index(drop=True)

    # 2. Clean holiday column
    df["holiday"] = df["holiday"].fillna("None")
    df["is_holiday"] = (df["holiday"] != "None").astype(int)

    # 3. Clean temperature outliers (0 Kelvin sensor faults)
    # Reasonable outdoor Kelvin range: 230K (-43C) to 320K (+47C)
    invalid_temp = (df["temp"] < 230) | (df["temp"] > 320)
    print(f"Found {invalid_temp.sum()} invalid temperature readings (<230K or >320K).")
    median_temp = df.loc[~invalid_temp, "temp"].median()
    df.loc[invalid_temp, "temp"] = median_temp
    df["temp_celsius"] = np.round(df["temp"] - 273.15, 2)

    # 4. Clean rain_1h extreme outliers (sensor errors > 100 mm/hr)
    invalid_rain = df["rain_1h"] > 100.0
    print(f"Found {invalid_rain.sum()} abnormal rainfall records (>100mm/h).")
    df.loc[invalid_rain, "rain_1h"] = 0.0

    # 5. Clean snow_1h
    df["snow_1h"] = df["snow_1h"].clip(lower=0.0, upper=50.0)

    # 6. Deduplicate multiple entries for the same hour
    # Group by hourly timestamp
    agg_funcs = {
        "is_holiday": "max",
        "holiday": "first",
        "temp": "mean",
        "temp_celsius": "mean",
        "rain_1h": "mean",
        "snow_1h": "mean",
        "clouds_all": "mean",
        "weather_main": lambda s: s.mode()[0] if not s.empty else "Clear",
        "weather_description": "first",
        "traffic_volume": "mean",
    }
    df_clean = df.groupby("date_time").agg(agg_funcs).reset_index()

    # Round numerical fields
    df_clean["temp"] = df_clean["temp"].round(2)
    df_clean["temp_celsius"] = df_clean["temp_celsius"].round(2)
    df_clean["rain_1h"] = df_clean["rain_1h"].round(2)
    df_clean["snow_1h"] = df_clean["snow_1h"].round(2)
    df_clean["clouds_all"] = df_clean["clouds_all"].round(1)
    df_clean["traffic_volume"] = df_clean["traffic_volume"].round().astype(int)

    final_rows = len(df_clean)
    print(f"Cleaned dataset rows: {final_rows} (consolidated from {initial_rows})")
    print(f"Date range: from {df_clean['date_time'].min()} to {df_clean['date_time'].max()}")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df_clean.to_csv(output_path, index=False)
    print(f"Saved cleaned dataset to: {output_path}")

    return df_clean


if __name__ == "__main__":
    preprocess_metro_dataset()
