"""
Traffic Signal Optimization & Coordination Endpoints.
Preserves /run and /coordinate-corridor and adds /signal & Bengaluru junction metadata.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.schemas.schemas import OptimizationRequest, CorridorCoordinationRequest
from backend.app.services.ga_optimizer import TrafficSignalGA
from backend.app.services.signal_optimizer import optimize_intersection_signal
from backend.app.services.sumo_simulation import run_signal_comparison_simulation
from backend.app.services.coordination_service import coordinate_corridor
from backend.app.services.city_registry import BENGALURU_NODES
from backend.app.models.db_models import SignalOptimizationRun, SignalTiming

router = APIRouter(prefix="/api/optimization", tags=["Signal Optimization & Coordination"])


@router.get("/intersections")
def get_optimizable_intersections():
    """Returns major Bengaluru signalized junctions selectable for signal optimization."""
    return [
        {
            "id": nid,
            "name": m["name"],
            "area": m["area"],
            "latitude": m["lat"],
            "longitude": m["lon"],
        }
        for nid, m in BENGALURU_NODES.items()
    ]


@router.post("/signal")
def optimize_signal_and_validate(req: OptimizationRequest, db: Session = Depends(get_db)):
    """
    Runs Genetic Algorithm signal optimization for the selected intersection & demands,
    logs timing recommendations to SQLite, and optionally runs analytical/SUMO validation.
    """
    try:
        res = optimize_intersection_signal(
            intersection_id=req.intersection_id,
            cycle_length=req.cycle_length,
            demands_vph=req.demands_vph,
            baseline_splits=req.baseline_splits,
            population_size=req.population_size,
            generations=req.generations,
        )

        run_record = SignalOptimizationRun(
            intersection_id=req.intersection_id,
            algorithm="Genetic Algorithm",
            cycle_length=req.cycle_length,
            baseline_delay_sec=res["baseline"]["metrics"]["avg_delay_sec"],
            optimized_delay_sec=res["optimized"]["metrics"]["avg_delay_sec"],
            improvement_percent=res["improvements"]["delay_reduction_percent"],
        )
        db.add(run_record)
        db.commit()
        db.refresh(run_record)

        opt_splits = res["optimized"]["splits"]
        timing_record = SignalTiming(
            optimization_run_id=run_record.id,
            phase_1_green=opt_splits[0],
            phase_2_green=opt_splits[1],
            phase_3_green=opt_splits[2],
            phase_4_green=opt_splits[3],
            yellow_time=3,
            all_red_time=1,
        )
        db.add(timing_record)
        db.commit()

        res["run_id"] = run_record.id

        if req.run_simulation:
            sim_comp = run_signal_comparison_simulation(
                baseline_splits=res["baseline"]["splits"],
                optimized_splits=opt_splits,
                demands_vph=req.demands_vph,
            )
            res["simulation_validation"] = sim_comp

        return res
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Signal optimization failed: {str(e)}")


@router.post("/run")
def run_genetic_algorithm(req: OptimizationRequest, db: Session = Depends(get_db)):
    """
    Legacy GA endpoint preserved for backward compatibility.
    """
    try:
        ga = TrafficSignalGA(
            cycle_length=req.cycle_length,
            population_size=req.population_size,
            generations=req.generations,
        )
        res = ga.optimize(demands_vph=req.demands_vph, baseline_splits=req.baseline_splits)

        run_record = SignalOptimizationRun(
            intersection_id=req.intersection_id,
            algorithm="Genetic Algorithm",
            cycle_length=req.cycle_length,
            baseline_delay_sec=res["baseline"]["metrics"]["avg_delay_sec"],
            optimized_delay_sec=res["optimized"]["metrics"]["avg_delay_sec"],
            improvement_percent=res["improvements"]["delay_reduction_percent"],
        )
        db.add(run_record)
        db.commit()
        db.refresh(run_record)

        opt_splits = res["optimized"]["splits"]
        timing_record = SignalTiming(
            optimization_run_id=run_record.id,
            phase_1_green=opt_splits[0],
            phase_2_green=opt_splits[1],
            phase_3_green=opt_splits[2],
            phase_4_green=opt_splits[3],
            yellow_time=3,
            all_red_time=1,
        )
        db.add(timing_record)
        db.commit()

        res["run_id"] = run_record.id
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Optimization failed: {str(e)}")


@router.post("/coordinate-corridor")
def run_corridor_coordination(req: CorridorCoordinationRequest):
    """Computes green-wave signal offsets and stop reduction for a multi-intersection corridor."""
    return coordinate_corridor(
        cycle_length=req.cycle_length,
        progression_speed_kmh=req.progression_speed_kmh,
    )


@router.get("/history")
def get_optimization_history(limit: int = 50, db: Session = Depends(get_db)):
    """Retrieves previous GA optimization run logs."""
    runs = db.query(SignalOptimizationRun).order_by(SignalOptimizationRun.created_at.desc()).limit(limit).all()
    results = []
    for r in runs:
        timing = db.query(SignalTiming).filter_by(optimization_run_id=r.id).first()
        results.append({
            "id": r.id,
            "intersection_id": r.intersection_id,
            "algorithm": r.algorithm,
            "cycle_length": r.cycle_length,
            "baseline_delay_sec": r.baseline_delay_sec,
            "optimized_delay_sec": r.optimized_delay_sec,
            "improvement_percent": r.improvement_percent,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
            "splits": [timing.phase_1_green, timing.phase_2_green, timing.phase_3_green, timing.phase_4_green] if timing else None,
        })
    return results
