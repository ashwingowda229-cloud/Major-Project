"""
SUMO Simulation Service Wrapper
Exposes network validation, installation status, and dynamic before-and-after
simulation comparison (honestly separating native TraCI execution from analytical fallback).
"""

from typing import Dict, Any, List, Optional
from simulation.traci_controller import (
    check_sumo_installation,
    validate_sumo_network,
    run_full_simulation_benchmark,
)


def get_simulation_environment_status() -> Dict[str, Any]:
    return check_sumo_installation()


def validate_network_files() -> Dict[str, Any]:
    return validate_sumo_network()


def run_signal_comparison_simulation(
    baseline_splits: Optional[List[int]] = None,
    optimized_splits: Optional[List[int]] = None,
    demands_vph: Optional[List[float]] = None,
) -> Dict[str, Any]:
    return run_full_simulation_benchmark(
        baseline_splits=baseline_splits,
        optimized_splits=optimized_splits,
        demands_vph=demands_vph,
    )
