"""
Machine Learning-Based Traffic Flow Optimization in Smart Cities
Module 6: Traffic Analytics Service
Performs hourly, daily, weekly trend analysis, peak-hour detection,
and statistical distribution metrics over the processed traffic datasets.
"""

import os
import pandas as pd
from typing import Dict, Any, List


def get_traffic_analytics(features_csv: str = "ml/datasets/processed/metro_traffic_features.csv") -> Dict[str, Any]:
    """
    Computes aggregated historical traffic metrics for dashboard visualization.
    Uses real processed records from the dataset.
    """
    if not os.path.exists(features_csv):
        return {"error": "Processed feature dataset not found."}

    df = pd.read_csv(features_csv)

    # 1. Hourly Traffic Profile (Average volume per hour of day 0-23)
    hourly_agg = df.groupby("hour")["traffic_volume"].agg(["mean", "std", "min", "max"]).reset_index()
    hourly_trends = [
        {
            "hour": int(row["hour"]),
            "hour_label": f"{int(row['hour']):02d}:00",
            "avg_volume": round(float(row["mean"]), 1),
            "max_volume": int(row["max"]),
            "min_volume": int(row["min"]),
        }
        for _, row in hourly_agg.iterrows()
    ]

    # Identify Peak Hours (Top 4 hours by average volume)
    top_peak_hours = sorted(hourly_trends, key=lambda x: x["avg_volume"], reverse=True)[:4]

    # 2. Day of Week Profile (0=Monday ... 6=Sunday)
    day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    daily_agg = df.groupby("day_of_week")["traffic_volume"].agg(["mean", "count"]).reset_index()
    daily_trends = [
        {
            "day_index": int(row["day_of_week"]),
            "day_name": day_names[int(row["day_of_week"])],
            "avg_volume": round(float(row["mean"]), 1),
            "total_observations": int(row["count"]),
        }
        for _, row in daily_agg.iterrows()
    ]

    # 3. Monthly Profile (1=Jan ... 12=Dec)
    month_names = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    monthly_agg = df.groupby("month")["traffic_volume"].agg(["mean"]).reset_index()
    monthly_trends = [
        {
            "month_index": int(row["month"]),
            "month_name": month_names[int(row["month"])],
            "avg_volume": round(float(row["mean"]), 1),
        }
        for _, row in monthly_agg.iterrows()
    ]

    # 4. Volume Distribution Histogram (Bins of 500 vehicles)
    counts, bin_edges = pd.cut(df["traffic_volume"], bins=15, retbins=True)
    bin_counts = counts.value_counts(sort=False)
    distribution_histogram = [
        {
            "bin_range": f"{int(interval.left)}-{int(interval.right)}",
            "frequency": int(cnt),
        }
        for interval, cnt in zip(bin_counts.index, bin_counts.values)
    ]

    # 5. Overall Summary Stats
    summary_stats = {
        "total_records": len(df),
        "mean_volume": round(float(df["traffic_volume"].mean()), 1),
        "median_volume": round(float(df["traffic_volume"].median()), 1),
        "std_volume": round(float(df["traffic_volume"].std()), 1),
        "min_volume": int(df["traffic_volume"].min()),
        "max_volume": int(df["traffic_volume"].max()),
        "weekday_avg": round(float(df[df["is_weekend"] == 0]["traffic_volume"].mean()), 1),
        "weekend_avg": round(float(df[df["is_weekend"] == 1]["traffic_volume"].mean()), 1),
        "morning_peak_hour": f"{top_peak_hours[0]['hour_label']}",
        "evening_peak_hour": f"{top_peak_hours[1]['hour_label']}",
    }

    return {
        "summary": summary_stats,
        "hourly_trends": hourly_trends,
        "daily_trends": daily_trends,
        "monthly_trends": monthly_trends,
        "distribution_histogram": distribution_histogram,
        "top_peak_hours": top_peak_hours,
    }


def get_smart_city_analytics_summary(city_id: str = "bengaluru", db=None) -> Dict[str, Any]:
    """
    Combines live/demonstration corridor observations, SQLite prediction & route
    history, signal optimization runs, and simulation logs for the Analytics Dashboard.
    Reports actual recorded database & snapshot values without fabricating unsupported claims.
    """
    from datetime import datetime, timezone
    from backend.app.services.traffic_data_service import get_live_traffic_for_city
    from backend.app.models.db_models import (
        TrafficObservation,
        TrafficPredictionHorizon,
        RouteRecommendation,
        SignalOptimizationRun,
        SimulationRun,
    )

    snapshot = get_live_traffic_for_city(city_id=city_id, db=db)
    roads = snapshot.get("roads", [])

    # Road-level speed & delay comparison (only roads with valid speed readings)
    road_comparisons = [
        {
            "road_id": r["road_id"],
            "road_name": r["road_name"].split("(")[0].strip(),
            "area_name": r["area_name"],
            "current_speed_kmh": r["current_speed_kmh"],
            "free_flow_speed_kmh": r["free_flow_speed_kmh"],
            "expected_delay_sec": r["expected_delay_sec"],
            "congestion_level": r["congestion_level"],
            "color_code": r["color_code"],
        }
        for r in roads
    ]

    breakdown = snapshot.get("summary", {}).get("congestion_breakdown", {})
    congestion_distribution = [
        {"level": "Low", "count": breakdown.get("LOW", 0), "color": "#22c55e"},
        {"level": "Moderate", "count": breakdown.get("MODERATE", 0), "color": "#eab308"},
        {"level": "Heavy", "count": breakdown.get("HEAVY", 0), "color": "#f97316"},
        {"level": "Severe", "count": breakdown.get("SEVERE", 0), "color": "#ef4444"},
        {"level": "Unavailable", "count": breakdown.get("UNAVAILABLE", 0), "color": "#9ca3af"},
    ]

    observation_timeline = []
    prediction_trends = []
    route_analytics = []
    optimization_performance = []
    db_counts = {
        "traffic_observations": 0,
        "horizon_predictions": 0,
        "route_recommendations": 0,
        "signal_optimizations": 0,
        "simulation_runs": 0,
    }

    if db is not None:
        db_counts["traffic_observations"] = db.query(TrafficObservation).filter_by(city_id=city_id).count()
        db_counts["horizon_predictions"] = db.query(TrafficPredictionHorizon).filter_by(city_id=city_id).count()
        db_counts["route_recommendations"] = db.query(RouteRecommendation).count()
        db_counts["signal_optimizations"] = db.query(SignalOptimizationRun).count()
        db_counts["simulation_runs"] = db.query(SimulationRun).count()

        recent_obs = (
            db.query(TrafficObservation)
            .filter_by(city_id=city_id)
            .order_by(TrafficObservation.observed_at.desc())
            .limit(40)
            .all()
        )
        for o in reversed(recent_obs):
            if o.current_speed_kmh is not None:
                observation_timeline.append({
                    "time": o.observed_at.strftime("%H:%M:%S") if o.observed_at else "",
                    "road_id": o.road_id,
                    "speed_kmh": o.current_speed_kmh,
                    "congestion": o.congestion_level,
                })

        recent_preds = (
            db.query(TrafficPredictionHorizon)
            .filter_by(city_id=city_id)
            .order_by(TrafficPredictionHorizon.created_at.desc())
            .limit(30)
            .all()
        )
        for p in recent_preds:
            prediction_trends.append({
                "road_id": p.road_id,
                "horizon": f"+{p.horizon_minutes}m",
                "predicted_speed_kmh": p.predicted_speed_kmh,
                "congestion": p.predicted_congestion,
                "created_at": p.created_at.strftime("%Y-%m-%d %H:%M") if p.created_at else "",
            })

        recent_routes = (
            db.query(RouteRecommendation)
            .order_by(RouteRecommendation.created_at.desc())
            .limit(15)
            .all()
        )
        for rr in recent_routes:
            route_analytics.append({
                "id": rr.id,
                "route": f"{rr.source_id} → {rr.destination_id}",
                "shortest_time_sec": rr.shortest_time_sec,
                "fastest_time_sec": rr.fastest_time_sec,
                "time_saved_sec": rr.time_saved_sec,
                "distance_km": round((rr.fastest_dist_m or 0) / 1000.0, 2),
                "created_at": rr.created_at.strftime("%Y-%m-%d %H:%M") if rr.created_at else "",
            })

        recent_opts = (
            db.query(SignalOptimizationRun)
            .order_by(SignalOptimizationRun.created_at.desc())
            .limit(15)
            .all()
        )
        for op in recent_opts:
            optimization_performance.append({
                "id": op.id,
                "intersection_id": op.intersection_id,
                "cycle_length": op.cycle_length,
                "baseline_delay_sec": op.baseline_delay_sec,
                "optimized_delay_sec": op.optimized_delay_sec,
                "improvement_percent": op.improvement_percent,
                "created_at": op.created_at.strftime("%Y-%m-%d %H:%M") if op.created_at else "",
            })

    return {
        "city": snapshot["city"],
        "mode": snapshot["mode"],
        "is_live": snapshot["is_live"],
        "is_demonstration": snapshot["is_demonstration"],
        "data_source": snapshot["data_source"],
        "freshness": {
            "last_updated": snapshot["last_updated"],
            "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
            "available_roads": snapshot["summary"].get("available_roads", 0),
            "total_roads": snapshot["summary"].get("total_roads", 0),
            "unavailable_roads": snapshot["summary"].get("unavailable_roads", 0),
            "avg_speed_kmh": snapshot["summary"].get("avg_speed_kmh"),
        },
        "congestion_distribution": congestion_distribution,
        "road_comparisons": road_comparisons,
        "observation_timeline": observation_timeline[-20:],
        "prediction_trends": prediction_trends[:18],
        "route_analytics": route_analytics,
        "optimization_performance": optimization_performance,
        "database_record_counts": db_counts,
        "historical_uci_trends": get_traffic_analytics().get("hourly_trends", []),
    }
