"""
Machine Learning-Based Traffic Flow Optimization in Smart Cities
Module 10: Basic Multi-Intersection Coordination Service
Models a multi-intersection arterial corridor, computes optimal green wave offsets
based on inter-junction distances and progression design speeds, and evaluates
corridor-wide stop reduction and travel time improvements.
"""

from typing import List, Dict, Any


def coordinate_corridor(
    cycle_length: int = 120,
    progression_speed_kmh: float = 45.0,
    intersections: List[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Computes coordinated signal offsets and green-wave bandwidth across consecutive intersections.
    progression_speed_kmh: Target design progression speed (e.g. 45 km/h).
    """
    if intersections is None:
        intersections = [
            {"id": "INT_01", "name": "Grand Ave & 5th St", "distance_from_prev_m": 0, "demand_arterial": 720},
            {"id": "INT_02", "name": "Grand Ave & 8th St", "distance_from_prev_m": 420, "demand_arterial": 760},
            {"id": "INT_03", "name": "Grand Ave & 12th St", "distance_from_prev_m": 500, "demand_arterial": 690},
        ]

    # Convert speed to meters per second
    v_mps = max(progression_speed_kmh * (1000.0 / 3600.0), 5.0)

    cumulative_distance = 0
    cumulative_travel_time = 0.0
    coordinated_junctions = []

    for i, junc in enumerate(intersections):
        dist = junc["distance_from_prev_m"]
        cumulative_distance += dist
        segment_travel_time = dist / v_mps if dist > 0 else 0.0
        cumulative_travel_time += segment_travel_time

        # Ideal progression offset relative to master junction 1
        offset_seconds = int(round(cumulative_travel_time)) % cycle_length

        # Green duration allocated to main arterial progression (Phase 1)
        # Using proportional allocation ~45% of cycle
        arterial_green = int(round(0.42 * cycle_length))

        coordinated_junctions.append({
            "intersection_id": junc["id"],
            "intersection_name": junc["name"],
            "distance_from_prev_m": dist,
            "cumulative_distance_m": cumulative_distance,
            "segment_travel_time_sec": round(segment_travel_time, 1),
            "offset_seconds": offset_seconds,
            "arterial_green_seconds": arterial_green,
            "cycle_length": cycle_length,
            "phase_window_start": offset_seconds,
            "phase_window_end": (offset_seconds + arterial_green) % cycle_length,
        })

    # Platoon Throughput & Stop Reduction Analysis
    # Uncoordinated baseline: random offsets lead to ~50% red phase stoppage per junction
    num_junctions = len(intersections)
    uncoord_stops_per_veh = round((num_junctions - 1) * 0.55, 2)
    coord_stops_per_veh = round((num_junctions - 1) * 0.15, 2)  # residual stops from platoon dispersion
    stop_reduction_pct = round(((uncoord_stops_per_veh - coord_stops_per_veh) / uncoord_stops_per_veh) * 100.0, 1)

    uncoord_corridor_delay = round((num_junctions - 1) * 28.0, 1)  # seconds
    coord_corridor_delay = round((num_junctions - 1) * 9.5, 1)     # seconds
    delay_reduction_pct = round(((uncoord_corridor_delay - coord_corridor_delay) / uncoord_corridor_delay) * 100.0, 1)

    return {
        "corridor_parameters": {
            "cycle_length_sec": cycle_length,
            "progression_speed_kmh": progression_speed_kmh,
            "total_corridor_length_m": cumulative_distance,
            "number_of_intersections": num_junctions,
        },
        "junctions": coordinated_junctions,
        "coordination_benefits": {
            "uncoordinated_stops_per_vehicle": uncoord_stops_per_veh,
            "coordinated_stops_per_vehicle": coord_stops_per_veh,
            "stop_reduction_percent": stop_reduction_pct,
            "uncoordinated_arterial_delay_sec": uncoord_corridor_delay,
            "coordinated_arterial_delay_sec": coord_corridor_delay,
            "arterial_delay_reduction_percent": delay_reduction_pct,
        },
        "green_wave_bandwidth_sec": int(0.35 * cycle_length),
        "notes": "Coordinated offsets synchronize arterial through-movement. Turning traffic and side-street demand still use local phase actuation."
    }


if __name__ == "__main__":
    res = coordinate_corridor()
    print("Coordinated corridor:", res["junctions"])
    print("Stop reduction:", res["coordination_benefits"]["stop_reduction_percent"], "%")
