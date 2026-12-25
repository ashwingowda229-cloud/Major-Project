"""
Machine Learning-Based Traffic Flow Optimization in Smart Cities
Module 1 (Sub-part): Multi-Approach Intersection Traffic Generator
Generates a realistic, synthetic intersection-level benchmark dataset
representing multi-approach vehicle arrivals, queue lengths, turning ratios,
and sensor records for traffic signal optimization & simulation.

DATASET METADATA:
- Origin: Synthetic / Simulated Traffic Sensor Benchmark
- Intersections: 3 Coordinated Corridors (Junction A, B, C)
- Approaches: Northbound (NB), Southbound (SB), Eastbound (EB), Westbound (WB)
- Interval: 15-minute aggregated counts over 30 days
"""

import os
import numpy as np
import pandas as pd


def generate_intersection_dataset(
    output_path: str = "ml/datasets/processed/intersection_traffic_data.csv",
    days: int = 30,
    seed: int = 42,
) -> pd.DataFrame:
    np.random.seed(seed)

    # 3 Intersections along a smart city corridor
    intersections = [
        {"id": "INT_01", "name": "Grand Avenue & 5th Street", "lat": 44.9778, "lon": -93.2650, "coord_offset": 0},
        {"id": "INT_02", "name": "Grand Avenue & 8th Street", "lat": 44.9810, "lon": -93.2680, "coord_offset": 15},
        {"id": "INT_03", "name": "Grand Avenue & 12th Street", "lat": 44.9850, "lon": -93.2720, "coord_offset": 30},
    ]

    start_date = pd.Timestamp("2026-10-01 00:00:00")
    total_intervals = days * 24 * 4  # 15-minute intervals
    timestamps = [start_date + pd.Timedelta(minutes=15 * i) for i in range(total_intervals)]

    records = []

    for ts in timestamps:
        hour = ts.hour
        minute = ts.minute
        time_decimal = hour + minute / 60.0
        day_of_week = ts.dayofweek
        is_weekend = int(day_of_week >= 5)

        # Circadian commuter volume profiles (Vehicles per 15-min interval)
        # Morning peak (07:30 - 09:30), Evening peak (16:30 - 18:30)
        morning_peak = np.exp(-0.5 * ((time_decimal - 8.25) / 1.2) ** 2)
        evening_peak = np.exp(-0.5 * ((time_decimal - 17.5) / 1.3) ** 2)
        midday_flow = 0.35 * np.exp(-0.5 * ((time_decimal - 13.0) / 3.0) ** 2)
        base_night_flow = 0.12

        activity_factor = base_night_flow + (0.75 * morning_peak + 0.85 * evening_peak + midday_flow)
        if is_weekend:
            # Flatter curve on weekends, shifted midday
            activity_factor = 0.15 + 0.65 * np.exp(-0.5 * ((time_decimal - 14.0) / 3.5) ** 2)

        for inter in intersections:
            # Base capacity per approach: ~450 veh/15min (~1800 veh/hr/lane saturation)
            # North-South is the major arterial (higher flow)
            ns_base = 220
            ew_base = 130

            # Add stochastic fluctuation
            noise_ns = np.random.normal(1.0, 0.08)
            noise_ew = np.random.normal(1.0, 0.09)

            vol_nb = int(max(5, ns_base * activity_factor * noise_ns))
            vol_sb = int(max(5, (ns_base * 0.95) * activity_factor * noise_ns))
            vol_eb = int(max(4, ew_base * activity_factor * noise_ew))
            vol_wb = int(max(4, (ew_base * 0.90) * activity_factor * noise_ew))

            total_vol = vol_nb + vol_sb + vol_eb + vol_wb

            # Speed modeling based on Volume-to-Capacity
            # Free flow speed = 50 km/h; congested speed can drop to 12 km/h
            v_c_ratio = total_vol / 500.0  # nominal 15-min capacity across all 4 approaches
            avg_speed = float(np.clip(50.0 / (1.0 + 0.5 * (v_c_ratio ** 3)), 10.0, 52.0))

            # Queue length (meters)
            avg_queue = float(np.clip(total_vol * 0.45 * (v_c_ratio ** 1.8), 0.0, 180.0))

            # Delay in seconds
            avg_delay = float(np.clip(12.0 + 25.0 * (v_c_ratio ** 2.2), 8.0, 110.0))

            # Level of Service / Congestion Category
            if avg_delay < 25.0 and avg_speed > 38.0:
                congestion_level = "Low Traffic"
                congestion_code = 0
            elif avg_delay < 55.0 and avg_speed > 22.0:
                congestion_level = "Medium Traffic"
                congestion_code = 1
            else:
                congestion_level = "High Traffic"
                congestion_code = 2

            records.append({
                "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "intersection_id": inter["id"],
                "intersection_name": inter["name"],
                "latitude": inter["lat"],
                "longitude": inter["lon"],
                "hour": hour,
                "day_of_week": day_of_week,
                "is_weekend": is_weekend,
                "vol_nb": vol_nb,
                "vol_sb": vol_sb,
                "vol_eb": vol_eb,
                "vol_wb": vol_wb,
                "total_volume": total_vol,
                "avg_speed_kmh": round(avg_speed, 2),
                "avg_queue_m": round(avg_queue, 2),
                "avg_delay_sec": round(avg_delay, 2),
                "congestion_level": congestion_level,
                "congestion_code": congestion_code,
                "dataset_type": "SIMULATED_INTERSECTION_BENCHMARK",
            })

    df = pd.DataFrame(records)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Generated {len(df)} records for intersection simulation benchmark at: {output_path}")
    return df


if __name__ == "__main__":
    generate_intersection_dataset()
