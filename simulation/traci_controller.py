"""
Machine Learning-Based Traffic Flow Optimization in Smart Cities
Modules 11 & 12: SUMO Simulation Controller & Before-and-After Evaluation
Executes both Scenario A (Baseline Fixed-Time) and Scenario B (GA-Optimized)
via Eclipse SUMO / TraCI if installed and network-validated, or via deterministic
analytical queuing benchmark when SUMO is unavailable (explicitly labelled).
"""

import os
import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Any, List


SIMULATION_ROOT = Path(__file__).resolve().parent
DEFAULT_NET_FILE = SIMULATION_ROOT / "networks" / "intersection.net.xml"
DEFAULT_CONFIG_FILE = SIMULATION_ROOT / "configs" / "simulation.sumocfg"


def validate_sumo_network(net_file: str = None) -> Dict[str, Any]:
    """
    Validates SUMO .net.xml structure for edges, traffic light logic,
    and lane-to-lane <connection> elements required for TraCI simulation.
    """
    target = Path(net_file) if net_file else DEFAULT_NET_FILE
    if not target.exists():
        return {
            "is_valid": False,
            "net_file": str(target),
            "issues": [f"Network XML not found at {target}"],
        }

    try:
        tree = ET.parse(target)
        root = tree.getroot()
        edges = root.findall("edge")
        junctions = root.findall("junction")
        tl_logics = root.findall("tlLogic")
        connections = root.findall("connection")

        issues = []
        if len(edges) == 0:
            issues.append("No <edge> elements found in network.")
        if len(tl_logics) == 0:
            issues.append("No <tlLogic> signal timing elements found.")
        if len(connections) == 0:
            issues.append(
                "No <connection> elements found linking incoming lanes to outgoing lanes; "
                "native SUMO vehicles require <connection> mappings across traffic light junctions."
            )

        # Verify tlLogic phase state lengths match connection count (16 links)
        phase_count = 0
        for tl in tl_logics:
            for ph in tl.findall("phase"):
                phase_count += 1
                state = ph.get("state", "")
                if connections and len(state) != len(connections):
                    issues.append(
                        f"tlLogic {tl.get('id')} phase state length ({len(state)}) != connection count ({len(connections)})."
                    )
                    break

        return {
            "is_valid": len(issues) == 0,
            "net_file": str(target),
            "edge_count": len(edges),
            "junction_count": len(junctions),
            "tl_logic_count": len(tl_logics),
            "phase_count": phase_count,
            "connection_count": len(connections),
            "issues": issues,
        }
    except Exception as exc:
        return {
            "is_valid": False,
            "net_file": str(target),
            "issues": [f"XML parse error: {exc}"],
        }


def check_sumo_installation() -> Dict[str, Any]:
    """
    Detects whether Eclipse SUMO is installed on the host operating system
    and validates the configured SUMO network artifacts.
    """
    sumo_home = os.environ.get("SUMO_HOME")
    sumo_bin = shutil.which("sumo") or shutil.which("sumo.exe")

    candidate_paths = [
        r"C:\Program Files (x86)\Eclipse\Sumo",
        r"C:\Program Files\Eclipse\Sumo",
        r"C:\Sumo",
    ]
    if not sumo_home:
        for cand in candidate_paths:
            if os.path.isdir(cand):
                sumo_home = cand
                break

    is_installed = bool(
        sumo_bin or (sumo_home and os.path.exists(os.path.join(sumo_home, "bin", "sumo.exe")))
    )
    network_validation = validate_sumo_network()

    instructions = (
        "Eclipse SUMO Installation Guide (Windows):\n"
        "1. Download Eclipse SUMO installer (v1.18+ or latest) from https://eclipse.dev/sumo/\n"
        "2. Run the installer and choose standard installation directory (e.g. C:\\Program Files\\Eclipse\\Sumo)\n"
        "3. Set system environment variable SUMO_HOME = C:\\Program Files\\Eclipse\\Sumo\n"
        "4. Add %SUMO_HOME%\\bin to your system PATH variable.\n"
        "5. Restart your terminal/command prompt and verify with: sumo --version"
    )

    return {
        "is_installed": is_installed,
        "sumo_home": sumo_home,
        "sumo_binary": sumo_bin,
        "network_valid": network_validation["is_valid"],
        "network_validation": network_validation,
        "instructions": instructions,
    }


def run_analytical_micro_sim(
    scenario_name: str,
    green_splits: List[int],
    duration_seconds: int = 3600,
    cycle_length: int = 120,
    demands_vph: List[float] = None,
) -> Dict[str, Any]:
    """
    Deterministic discrete-time (1 Hz) analytical queuing benchmark used ONLY
    when Eclipse SUMO is not installed or network validation is pending.
    Clearly labelled as non-SUMO analytical simulation.
    """
    if demands_vph is None:
        demands_vph = [750.0, 240.0, 480.0, 180.0]

    sat_flow_per_sec = 1800.0 / 3600.0
    clearance_sec = 4

    current_time = 0
    phase_windows = []
    for phase_idx in range(4):
        g = green_splits[phase_idx]
        phase_windows.append((phase_idx, current_time, current_time + g))
        current_time += g + clearance_sec

    queues = [0.0, 0.0, 0.0, 0.0]
    total_waiting_time = 0.0
    total_stops = 0
    total_vehicles_arrived = [0.0, 0.0, 0.0, 0.0]
    total_vehicles_served = [0.0, 0.0, 0.0, 0.0]
    timeline_logs = []

    for sec in range(duration_seconds):
        sec_in_cycle = sec % cycle_length
        active_phase = -1
        for p_idx, p_start, p_end in phase_windows:
            if p_start <= sec_in_cycle < p_end:
                active_phase = p_idx
                break

        for p in range(4):
            arrival_rate_per_sec = demands_vph[p] / 3600.0
            queues[p] += arrival_rate_per_sec
            total_vehicles_arrived[p] += arrival_rate_per_sec

            if active_phase == p and queues[p] > 0.0:
                departure = min(queues[p], sat_flow_per_sec)
                queues[p] -= departure
                total_vehicles_served[p] += departure
            else:
                total_waiting_time += queues[p]
                if active_phase != p:
                    total_stops += arrival_rate_per_sec

        if (sec + 1) % 300 == 0 or sec == duration_seconds - 1:
            interval_min = (sec + 1) // 60
            timeline_logs.append({
                "time_minute": interval_min,
                "current_queue_total": round(sum(queues), 1),
                "throughput_cumulative": round(sum(total_vehicles_served)),
                "avg_delay_so_far": round(total_waiting_time / max(sum(total_vehicles_served), 1.0), 1),
            })

    total_served = sum(total_vehicles_served)
    avg_waiting_time = total_waiting_time / max(total_served, 1.0)
    avg_queue_len = sum(queues) / 4.0

    return {
        "scenario": scenario_name,
        "sumo_executed": False,
        "engine": "Analytical Queuing Benchmark (SUMO Not Installed / Not Executed)",
        "duration_seconds": duration_seconds,
        "green_splits": green_splits,
        "total_vehicles_served": int(round(total_served)),
        "total_vehicles_arrived": int(round(sum(total_vehicles_arrived))),
        "avg_waiting_time_sec": round(avg_waiting_time, 2),
        "avg_queue_length_veh": round(avg_queue_len, 2),
        "total_vehicle_stops": int(round(total_stops)),
        "timeline_progression": timeline_logs,
    }


def _build_traci_phases(traci_module, green_splits: List[int], yellow_time: int = 3, all_red_time: int = 1):
    """
    Constructs 8 conflict-free SUMO signal phases (4 green + 4 clearance) matching J0's 16-link
    connection layout so GA green_splits are genuinely enforced inside SUMO.
    """
    clearance = yellow_time + all_red_time
    phase_states = [
        ("GGGrrrrrGGGrrrrr", "yyyrrrrryyyrrrrr"),  # Phase 1: N-S Through & Right
        ("rrrGrrrrrrrGrrrr", "rrryrrrrrrryrrrr"),  # Phase 2: N-S Protected Left
        ("rrrrGGGrrrrrGGGr", "rrrryyyrrrrryyyr"),  # Phase 3: E-W Through & Right
        ("rrrrrrrGrrrrrrrG", "rrrrrrryrrrrrrry"),  # Phase 4: E-W Protected Left
    ]
    phases = []
    for idx, (green_state, yellow_state) in enumerate(phase_states):
        g_dur = int(green_splits[idx]) if idx < len(green_splits) else 26
        phases.append(traci_module.trafficlight.Phase(g_dur, green_state))
        phases.append(traci_module.trafficlight.Phase(clearance, yellow_state))
    return phases


def execute_sumo_traci(
    scenario_name: str,
    green_splits: List[int],
    config_file: str = None,
    duration_seconds: int = 3600,
    tl_id: str = "J0",
) -> Dict[str, Any]:
    """
    Executes native SUMO micro-simulation via TraCI, injecting custom 4-phase
    green_splits into traffic light J0 and collecting step-level metrics.
    """
    import traci

    cfg = str(Path(config_file) if config_file else DEFAULT_CONFIG_FILE)
    sumo_bin = shutil.which("sumo") or "sumo"
    sumo_cmd = [sumo_bin, "-c", cfg, "--no-step-log", "true", "--waiting-time-memory", str(duration_seconds)]
    traci.start(sumo_cmd)

    total_waiting_time = 0.0
    total_halts = 0
    total_arrived = 0
    total_departed = 0
    cumulative_queue_samples = 0.0
    timeline_logs = []

    try:
        # Apply custom GA / baseline green splits to the target junction
        tl_ids = traci.trafficlight.getIDList()
        if tl_id in tl_ids:
            phases = _build_traci_phases(traci, green_splits)
            logic = traci.trafficlight.Logic("custom_ga", 0, 0, phases)
            traci.trafficlight.setProgramLogic(tl_id, logic)
            traci.trafficlight.setProgram(tl_id, "custom_ga")

        for step in range(1, duration_seconds + 1):
            traci.simulationStep()
            total_departed += traci.simulation.getDepartedNumber()
            total_arrived += traci.simulation.getArrivedNumber()

            veh_ids = traci.vehicle.getIDList()
            step_halted = 0
            for vid in veh_ids:
                if traci.vehicle.getSpeed(vid) < 0.1:
                    step_halted += 1
                    total_waiting_time += 1.0
            total_halts += step_halted
            cumulative_queue_samples += step_halted

            if step % 300 == 0 or step == duration_seconds:
                timeline_logs.append({
                    "time_minute": step // 60,
                    "current_queue_total": float(step_halted),
                    "throughput_cumulative": int(total_arrived),
                    "avg_delay_so_far": round(total_waiting_time / max(total_arrived, 1), 1),
                })
    finally:
        traci.close()

    return {
        "scenario": scenario_name,
        "sumo_executed": True,
        "engine": "Eclipse SUMO Micro-Simulation (TraCI Live)",
        "duration_seconds": duration_seconds,
        "green_splits": green_splits,
        "total_vehicles_served": int(total_arrived),
        "total_vehicles_arrived": int(total_departed),
        "avg_waiting_time_sec": round(total_waiting_time / max(total_arrived, 1), 2),
        "avg_queue_length_veh": round(cumulative_queue_samples / max(duration_seconds, 1), 2),
        "total_vehicle_stops": int(total_halts),
        "timeline_progression": timeline_logs,
    }


def run_full_simulation_benchmark(
    baseline_splits: List[int] = None,
    optimized_splits: List[int] = None,
    demands_vph: List[float] = None,
) -> Dict[str, Any]:
    """
    Executes Scenario A (Baseline) and Scenario B (GA-Optimized) under identical parameters.
    Only reports SUMO execution when Eclipse SUMO actually runs via TraCI; otherwise
    uses and explicitly labels the analytical queuing benchmark.
    """
    if baseline_splits is None:
        baseline_splits = [26, 26, 26, 26]
    if optimized_splits is None:
        optimized_splits = [50, 10, 32, 12]
    if demands_vph is None:
        demands_vph = [750.0, 240.0, 480.0, 180.0]

    sumo_status = check_sumo_installation()
    sumo_execution_error = None

    if sumo_status["is_installed"] and sumo_status["network_valid"]:
        try:
            res_baseline = execute_sumo_traci("Scenario A: Baseline Fixed-Time", baseline_splits)
            res_optimized = execute_sumo_traci("Scenario B: GA Optimized", optimized_splits)
        except Exception as exc:
            sumo_execution_error = str(exc)
            print(f"[SUMO] TraCI execution failed ({exc}). Falling back to analytical benchmark.")
            res_baseline = run_analytical_micro_sim("Scenario A: Baseline Fixed-Time", baseline_splits, demands_vph=demands_vph)
            res_optimized = run_analytical_micro_sim("Scenario B: GA Optimized", optimized_splits, demands_vph=demands_vph)
    else:
        if sumo_status["is_installed"] and not sumo_status["network_valid"]:
            sumo_execution_error = "; ".join(sumo_status["network_validation"]["issues"])
        else:
            sumo_execution_error = "Eclipse SUMO binary not detected on host."
        res_baseline = run_analytical_micro_sim("Scenario A: Baseline Fixed-Time", baseline_splits, demands_vph=demands_vph)
        res_optimized = run_analytical_micro_sim("Scenario B: GA Optimized", optimized_splits, demands_vph=demands_vph)

    base_wait = res_baseline["avg_waiting_time_sec"]
    opt_wait = res_optimized["avg_waiting_time_sec"]
    wait_imp = round(((base_wait - opt_wait) / base_wait) * 100.0, 2) if base_wait > 0 else 0.0

    base_q = res_baseline["avg_queue_length_veh"]
    opt_q = res_optimized["avg_queue_length_veh"]
    queue_imp = round(((base_q - opt_q) / base_q) * 100.0, 2) if base_q > 0 else 0.0

    base_stops = res_baseline["total_vehicle_stops"]
    opt_stops = res_optimized["total_vehicle_stops"]
    stops_imp = round(((base_stops - opt_stops) / base_stops) * 100.0, 2) if base_stops > 0 else 0.0

    base_tp = res_baseline["total_vehicles_served"]
    opt_tp = res_optimized["total_vehicles_served"]
    tp_imp = round(((opt_tp - base_tp) / base_tp) * 100.0, 2) if base_tp > 0 else 0.0

    comparison = {
        "sumo_environment": sumo_status,
        "sumo_executed": bool(res_optimized.get("sumo_executed", False)),
        "sumo_execution_note": sumo_execution_error or "Executed cleanly via Eclipse SUMO TraCI.",
        "simulation_parameters": {
            "duration_seconds": 3600,
            "cycle_length_seconds": 120,
            "total_demand_vph": sum(demands_vph),
            "demand_breakdown_vph": demands_vph,
        },
        "baseline_scenario": res_baseline,
        "optimized_scenario": res_optimized,
        "percentage_improvements": {
            "waiting_time_reduction_percent": wait_imp,
            "queue_length_reduction_percent": queue_imp,
            "stops_reduction_percent": stops_imp,
            "throughput_increase_percent": tp_imp,
        },
        "comparison_metrics_table": [
            {
                "metric_name": "Average Waiting Time (s/veh)",
                "baseline_value": base_wait,
                "optimized_value": opt_wait,
                "improvement_percent": f"{wait_imp}%",
                "unit": "seconds",
                "direction": "lower_is_better",
            },
            {
                "metric_name": "Average Queue Length",
                "baseline_value": base_q,
                "optimized_value": opt_q,
                "improvement_percent": f"{queue_imp}%",
                "unit": "vehicles",
                "direction": "lower_is_better",
            },
            {
                "metric_name": "Total Vehicle Stops",
                "baseline_value": base_stops,
                "optimized_value": opt_stops,
                "improvement_percent": f"{stops_imp}%",
                "unit": "stops",
                "direction": "lower_is_better",
            },
            {
                "metric_name": "Total Vehicles Served (Throughput)",
                "baseline_value": base_tp,
                "optimized_value": opt_tp,
                "improvement_percent": f"{tp_imp}%",
                "unit": "vehicles/hour",
                "direction": "higher_is_better",
            },
        ],
    }

    results_dir = SIMULATION_ROOT / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    with open(results_dir / "simulation_comparison.json", "w") as f:
        json.dump(comparison, f, indent=2)

    return comparison


if __name__ == "__main__":
    comp = run_full_simulation_benchmark()
    print("SUMO Installed:", comp["sumo_environment"]["is_installed"])
    print("SUMO Executed:", comp["sumo_executed"])
    print("Engine:", comp["baseline_scenario"]["engine"])
    print("Waiting Time Improvement:", comp["percentage_improvements"]["waiting_time_reduction_percent"], "%")
    print("Queue Length Improvement:", comp["percentage_improvements"]["queue_length_reduction_percent"], "%")
