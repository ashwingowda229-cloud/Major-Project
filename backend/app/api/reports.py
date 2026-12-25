"""
Downloadable Reports and Analytics CSV Export Endpoints.
"""

import io
import csv
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.models.db_models import (
    PredictionHistory,
    SignalOptimizationRun,
    SimulationRun,
)
from backend.app.services.ml_service import load_metrics_summary

router = APIRouter(prefix="/api/reports", tags=["Reports & Exports"])


@router.get("/download/{report_type}")
def download_csv_report(report_type: str, db: Session = Depends(get_db)):
    """
    Generates and returns downloadable CSV files for:
    - 'predictions'
    - 'model_benchmarks'
    - 'optimizations'
    - 'simulations'
    """
    output = io.StringIO()
    writer = csv.writer(output)

    if report_type == "predictions":
        writer.writerow(["ID", "Model Used", "Hour", "Day of Week", "Temp Celsius", "Rain 1h", "Predicted Volume", "Timestamp"])
        records = db.query(PredictionHistory).order_by(PredictionHistory.created_at.desc()).all()
        for r in records:
            writer.writerow([r.id, r.model_name, r.hour, r.day_of_week, r.temp_celsius, r.rain_1h, r.predicted_volume, r.created_at])
        filename = "traffic_predictions_report.csv"

    elif report_type == "model_benchmarks":
        writer.writerow(["Model Name", "Task Type", "MAE", "RMSE", "R2 Score", "Accuracy", "F1 Score"])
        summary = load_metrics_summary()
        for name, metrics in summary.get("regression_benchmarks", {}).items():
            writer.writerow([name, "Regression", metrics.get("mae"), metrics.get("rmse"), metrics.get("r2"), "N/A", "N/A"])
        for name, metrics in summary.get("classification_benchmarks", {}).items():
            writer.writerow([name, "Classification", "N/A", "N/A", "N/A", f"{metrics.get('accuracy')*100:.2f}%", metrics.get("f1_score")])
        filename = "model_evaluation_benchmarks.csv"

    elif report_type == "optimizations":
        writer.writerow(["ID", "Intersection", "Algorithm", "Cycle Length (s)", "Baseline Delay (s)", "Optimized Delay (s)", "Improvement (%)", "Timestamp"])
        records = db.query(SignalOptimizationRun).order_by(SignalOptimizationRun.created_at.desc()).all()
        for r in records:
            writer.writerow([r.id, r.intersection_id, r.algorithm, r.cycle_length, r.baseline_delay_sec, r.optimized_delay_sec, r.improvement_percent, r.created_at])
        filename = "genetic_algorithm_optimizations.csv"

    elif report_type == "simulations":
        writer.writerow(["ID", "Scenario", "Engine", "Duration (s)", "Vehicles Served", "Avg Waiting Time (s)", "Avg Queue (veh)", "Vehicle Stops", "Timestamp"])
        records = db.query(SimulationRun).order_by(SimulationRun.created_at.desc()).all()
        for r in records:
            writer.writerow([r.id, r.scenario_type, r.engine, r.duration_seconds, r.total_vehicles_served, r.avg_waiting_time_sec, r.avg_queue_length_veh, r.total_vehicle_stops, r.created_at])
        filename = "simulation_evaluation_runs.csv"

    else:
        raise HTTPException(status_code=400, detail="Unknown report type requested.")

    csv_content = output.getvalue()
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
