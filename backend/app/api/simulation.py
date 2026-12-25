"""
SUMO Simulation & Before-and-After Performance Evaluation Endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.models.db_models import SimulationRun, SimulationPerformanceMetric
from simulation.traci_controller import (
    check_sumo_installation,
    run_full_simulation_benchmark,
)

router = APIRouter(prefix="/api/simulation", tags=["SUMO Simulation & Performance Evaluation"])


@router.get("/sumo-status")
def get_sumo_status():
    """Returns detected Eclipse SUMO installation status and environment configuration."""
    return check_sumo_installation()


@router.post("/run-benchmark")
def run_simulation(db: Session = Depends(get_db)):
    """
    Executes identical Scenario A (Baseline Fixed-Time) and Scenario B (GA-Optimized)
    micro-simulations and returns verified performance improvements.
    """
    try:
        comparison = run_full_simulation_benchmark()

        # Persist to database
        baseline = comparison["baseline_scenario"]
        optimized = comparison["optimized_scenario"]
        improvements = comparison["percentage_improvements"]

        sim_record = SimulationRun(
            scenario_type="Baseline vs GA-Optimized Comparative Benchmark",
            engine=optimized["engine"],
            duration_seconds=comparison["simulation_parameters"]["duration_seconds"],
            total_vehicles_served=optimized["total_vehicles_served"],
            avg_waiting_time_sec=optimized["avg_waiting_time_sec"],
            avg_queue_length_veh=optimized["avg_queue_length_veh"],
            total_vehicle_stops=optimized["total_vehicle_stops"],
        )
        db.add(sim_record)
        db.commit()
        db.refresh(sim_record)

        for row in comparison["comparison_metrics_table"]:
            metric_entry = SimulationPerformanceMetric(
                simulation_run_id=sim_record.id,
                metric_name=row["metric_name"],
                baseline_val=row["baseline_value"],
                optimized_val=row["optimized_value"],
                improvement_percent=float(row["improvement_percent"].replace("%", "")),
            )
            db.add(metric_entry)
        db.commit()

        comparison["db_run_id"] = sim_record.id
        return comparison
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Simulation execution failed: {str(e)}")


@router.get("/history")
def get_simulation_history(limit: int = 50, db: Session = Depends(get_db)):
    """Retrieves previous simulation execution logs."""
    runs = db.query(SimulationRun).order_by(SimulationRun.created_at.desc()).limit(limit).all()
    results = []
    for r in runs:
        metrics = db.query(SimulationPerformanceMetric).filter_by(simulation_run_id=r.id).all()
        results.append({
            "id": r.id,
            "scenario_type": r.scenario_type,
            "engine": r.engine,
            "duration_seconds": r.duration_seconds,
            "total_vehicles_served": r.total_vehicles_served,
            "avg_waiting_time_sec": r.avg_waiting_time_sec,
            "avg_queue_length_veh": r.avg_queue_length_veh,
            "total_vehicle_stops": r.total_vehicle_stops,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
            "metrics": [
                {
                    "name": m.metric_name,
                    "baseline": m.baseline_val,
                    "optimized": m.optimized_val,
                    "improvement_percent": f"{m.improvement_percent}%",
                }
                for m in metrics
            ],
        })
    return results
