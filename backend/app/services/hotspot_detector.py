"""
Machine Learning-Based Traffic Flow Optimization in Smart Cities
Module 6 (Sub-part): Congestion Hotspot Detection Engine
Evaluates real-time and historical intersection operational metrics
(Volume-to-Capacity ratio, speed deficit, and queue length accumulation)
to classify congestion severity and generate automated signal recommendations.
"""

import os
import pandas as pd
from typing import List, Dict, Any


def detect_hotspots(
    dataset_csv: str = "ml/datasets/processed/intersection_traffic_data.csv",
    time_filter_hour: int = None,
) -> List[Dict[str, Any]]:
    """
    Scans intersection traffic records to identify critical congestion bottlenecks.
    Calculates a multi-factor Congestion Severity Index (CSI) between 0.0 and 1.0.
    """
    if not os.path.exists(dataset_csv):
        return []

    df = pd.read_csv(dataset_csv)

    if time_filter_hour is not None:
        df_filtered = df[df["hour"] == time_filter_hour]
        if df_filtered.empty:
            df_filtered = df
    else:
        # Default to evening peak hour (17:00) to demonstrate realistic hotspot conditions
        df_filtered = df[df["hour"] == 17]

    # Aggregate by intersection
    agg = df_filtered.groupby(["intersection_id", "intersection_name", "latitude", "longitude"]).agg({
        "total_volume": "mean",
        "avg_speed_kmh": "mean",
        "avg_queue_m": "mean",
        "avg_delay_sec": "mean",
    }).reset_index()

    hotspots = []
    nominal_capacity = 500.0  # vehicles / 15-min
    free_flow_speed = 50.0    # km/h
    max_queue_ref = 150.0     # meters

    for _, row in agg.iterrows():
        vol = float(row["total_volume"])
        speed = float(row["avg_speed_kmh"])
        queue = float(row["avg_queue_m"])
        delay = float(row["avg_delay_sec"])

        # Multi-factor Congestion Severity Index (0.0 to 1.0)
        vc_ratio = min(vol / nominal_capacity, 1.2)
        speed_deficit = max(0.0, (free_flow_speed - speed) / free_flow_speed)
        queue_ratio = min(queue / max_queue_ref, 1.2)

        csi = round(0.40 * vc_ratio + 0.35 * speed_deficit + 0.25 * queue_ratio, 3)

        if csi >= 0.70:
            severity = "Critical"
            badge_color = "#ef4444"  # Red
            recommendation = "Deploy adaptive signal extension (+15s green on arterial) and upstream metering."
        elif csi >= 0.52:
            severity = "High"
            badge_color = "#f97316"  # Orange
            recommendation = "Adjust phase split towards peak approach and synchronize corridor green wave offset."
        elif csi >= 0.35:
            severity = "Moderate"
            badge_color = "#eab308"  # Yellow
            recommendation = "Maintain coordinated semi-actuated timings; monitor turning queues."
        else:
            severity = "Low"
            badge_color = "#22c55e"  # Green
            recommendation = "Operating within nominal level of service (Free flow)."

        hotspots.append({
            "intersection_id": row["intersection_id"],
            "intersection_name": row["intersection_name"],
            "latitude": float(row["latitude"]),
            "longitude": float(row["longitude"]),
            "avg_volume": round(vol, 1),
            "avg_speed_kmh": round(speed, 1),
            "avg_queue_m": round(queue, 1),
            "avg_delay_sec": round(delay, 1),
            "congestion_index": csi,
            "severity": severity,
            "badge_color": badge_color,
            "recommended_action": recommendation,
        })

    # Sort hotspots by congestion index descending
    hotspots.sort(key=lambda x: x["congestion_index"], reverse=True)
    return hotspots
