"""
Signal Optimizer Service (Bengaluru Junction-Aware Wrapper around TrafficSignalGA)
Preserves the authentic Genetic Algorithm implementation and pairs it with
selected Bengaluru intersections, baseline splits, and optional analytical/SUMO evaluation.
"""

from typing import Dict, Any, List, Optional
from backend.app.services.ga_optimizer import TrafficSignalGA
from backend.app.services.city_registry import BENGALURU_NODES


def optimize_intersection_signal(
    intersection_id: str = "BLR_SILKBOARD",
    cycle_length: int = 120,
    demands_vph: Optional[List[float]] = None,
    baseline_splits: Optional[List[int]] = None,
    population_size: int = 40,
    generations: int = 35,
) -> Dict[str, Any]:
    """
    Executes Genetic Algorithm signal timing optimization for a selected intersection.
    Respects min/max green constraints and exact cycle budget conservation.
    """
    ga = TrafficSignalGA(
        cycle_length=cycle_length,
        population_size=population_size,
        generations=generations,
    )
    res = ga.optimize(demands_vph=demands_vph, baseline_splits=baseline_splits)

    node_meta = BENGALURU_NODES.get(intersection_id, {})
    res["intersection"] = {
        "intersection_id": intersection_id,
        "intersection_name": node_meta.get("name", intersection_id),
        "area": node_meta.get("area", "Bengaluru"),
    }
    res["disclaimer"] = (
        "Research prototype recommendation based on Webster delay modeling and analytical simulation. "
        "Does not directly control public traffic signals."
    )
    return res
