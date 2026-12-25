"""
Smart Bengaluru & Multi-City Route Optimization Engine
Builds a connected bidirectional road network graph over verified Bengaluru
corridors weighted dynamically by current/demonstration traffic observations,
and integrates live provider routing (TomTom / Mappls) when configured.
Returns Best Route + up to 2 Alternative connected routes with clear source tags.
"""

import math
from itertools import islice
from typing import Dict, Any, List, Optional, Tuple
import networkx as nx
from sqlalchemy.orm import Session

from backend.app.services.city_registry import (
    get_city_info,
    BENGALURU_NODES,
    BENGALURU_ROAD_SEGMENTS,
)
from backend.app.services.geocoding_service import search_locations
from backend.app.services.traffic_data_service import get_live_traffic_for_city
from backend.app.services.traffic_provider import get_traffic_provider, CONGESTION_COLOR_MAP


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _resolve_endpoint(
    query_or_id: Optional[str],
    lat: Optional[float],
    lon: Optional[float],
    city_id: str,
) -> Dict[str, Any]:
    """Resolves a junction ID, free-text location, or coordinates into a node & geo coordinate."""
    if lat is not None and lon is not None:
        nearest_id, nearest_dist = _nearest_corridor_node(lat, lon)
        return {
            "query": query_or_id or f"{lat:.4f}, {lon:.4f}",
            "resolved_name": query_or_id or BENGALURU_NODES[nearest_id]["name"],
            "latitude": float(lat),
            "longitude": float(lon),
            "nearest_node_id": nearest_id,
            "snap_distance_m": round(nearest_dist, 1),
            "source": "Direct Coordinates",
        }

    raw = (query_or_id or "").strip()
    if not raw:
        raise ValueError("Origin and destination cannot be empty.")

    # Direct node ID match
    upper = raw.upper()
    if upper in BENGALURU_NODES:
        n = BENGALURU_NODES[upper]
        return {
            "query": raw,
            "resolved_name": n["name"],
            "latitude": n["lat"],
            "longitude": n["lon"],
            "nearest_node_id": upper,
            "snap_distance_m": 0.0,
            "source": "Verified Bengaluru Junction Directory",
        }

    # Geocode search
    search_res = search_locations(raw, city_id=city_id, limit=3, use_external=True)
    if not search_res["results"]:
        raise ValueError(f"Could not resolve location '{raw}' in {city_id}.")

    top = search_res["results"][0]
    nearest_id, nearest_dist = _nearest_corridor_node(top["latitude"], top["longitude"])
    return {
        "query": raw,
        "resolved_name": top["name"],
        "display_name": top["display_name"],
        "latitude": top["latitude"],
        "longitude": top["longitude"],
        "nearest_node_id": top["id"] if top["id"] in BENGALURU_NODES else nearest_id,
        "snap_distance_m": 0.0 if top["id"] in BENGALURU_NODES else round(nearest_dist, 1),
        "source": top["source"],
    }


def _nearest_corridor_node(lat: float, lon: float) -> Tuple[str, float]:
    best_id = None
    best_dist = float("inf")
    for nid, n in BENGALURU_NODES.items():
        d = _haversine_m(lat, lon, n["lat"], n["lon"])
        if d < best_dist:
            best_dist = d
            best_id = nid
    return best_id, best_dist


def _build_bengaluru_graph(traffic_snapshot: Dict[str, Any]) -> nx.DiGraph:
    """Constructs a connected bidirectional graph weighted by current observed/demo speeds."""
    g = nx.DiGraph()
    for nid, n in BENGALURU_NODES.items():
        g.add_node(nid, **n)

    road_lookup = {r["road_id"]: r for r in traffic_snapshot.get("roads", [])}

    for seg in BENGALURU_ROAD_SEGMENTS:
        obs = road_lookup.get(seg["road_id"], {})
        dist_m = float(seg["distance_m"])
        ff_speed = float(seg["free_flow_speed_kmh"])
        ff_time_sec = (dist_m / 1000.0) / ff_speed * 3600.0

        curr_speed = obs.get("current_speed_kmh")
        if curr_speed and curr_speed > 0:
            tt_sec = (dist_m / 1000.0) / float(curr_speed) * 3600.0
            has_traffic_metric = True
        else:
            # Unavailable segment uses nominal free-flow baseline for connectivity while flagging unknown traffic
            tt_sec = ff_time_sec
            has_traffic_metric = False

        waypoints = seg["waypoints"]
        edge_attrs = {
            "road_id": seg["road_id"],
            "road_name": seg["road_name"],
            "area_name": seg["area_name"],
            "distance_m": dist_m,
            "free_flow_speed_kmh": ff_speed,
            "current_speed_kmh": curr_speed,
            "free_flow_sec": round(ff_time_sec, 1),
            "travel_time_sec": round(tt_sec, 1),
            "expected_delay_sec": round(max(0.0, tt_sec - ff_time_sec), 1) if has_traffic_metric else None,
            "congestion_level": obs.get("congestion_level", "UNAVAILABLE"),
            "color_code": obs.get("color_code", CONGESTION_COLOR_MAP["UNAVAILABLE"]),
            "has_traffic_metric": has_traffic_metric,
        }

        u, v = seg["from_node"], seg["to_node"]
        g.add_edge(u, v, waypoints=waypoints, **edge_attrs)
        g.add_edge(v, u, waypoints=list(reversed(waypoints)), **edge_attrs)

    return g


def recommend_smart_routes(
    origin: Optional[str] = None,
    destination: Optional[str] = None,
    origin_lat: Optional[float] = None,
    origin_lon: Optional[float] = None,
    dest_lat: Optional[float] = None,
    dest_lon: Optional[float] = None,
    city_id: str = "bengaluru",
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    """
    Computes up to 3 connected routes (Best Route + Alternative 1 + Alternative 2).
    Uses live traffic-aware provider routing when credentials are configured,
    and falls back transparently to our connected Bengaluru corridor Dijkstra graph.
    """
    city = get_city_info(city_id)
    orig_info = _resolve_endpoint(origin, origin_lat, origin_lon, city["city_id"])
    dest_info = _resolve_endpoint(destination, dest_lat, dest_lon, city["city_id"])

    if (
        abs(orig_info["latitude"] - dest_info["latitude"]) < 1e-5
        and abs(orig_info["longitude"] - dest_info["longitude"]) < 1e-5
    ):
        raise ValueError("Origin and destination resolve to the same coordinates. Please pick two distinct locations.")

    provider = get_traffic_provider()

    # 1. Try live provider traffic-aware routing if enabled
    if provider.is_live:
        prov_res = provider.fetch_routes(
            orig_lat=orig_info["latitude"],
            orig_lon=orig_info["longitude"],
            dest_lat=dest_info["latitude"],
            dest_lon=dest_info["longitude"],
            max_alternatives=2,
        )
        if prov_res.get("available") and prov_res.get("routes"):
            return {
                "city": city["city_id"],
                "origin": orig_info,
                "destination": dest_info,
                "mode": "LIVE_PROVIDER_ROUTING",
                "is_live": True,
                "is_demonstration": False,
                "routing_source": prov_res["routes"][0]["source"],
                "routes": prov_res["routes"],
                "recommendation_note": (
                    f"Routes computed dynamically using {prov_res['routes'][0]['source']}."
                ),
            }

    if city["city_id"] != "bengaluru":
        return {
            "city": city["city_id"],
            "origin": orig_info,
            "destination": dest_info,
            "mode": "UNAVAILABLE",
            "is_live": False,
            "is_demonstration": not provider.is_live,
            "routing_source": "Unavailable",
            "routes": [],
            "recommendation_note": (
                f"Local road network routing is currently validated for Bengaluru only. Configure TomTom/Mappls credentials for {city['name']} routing."
            ),
        }

    # 2. Connected Bengaluru Corridor Network Routing (Yen's k-shortest simple paths)
    o_node = orig_info["nearest_node_id"]
    d_node = dest_info["nearest_node_id"]
    if o_node == d_node:
        raise ValueError(
            f"Both locations snap to the same corridor junction ({BENGALURU_NODES[o_node]['name']}). "
            "Please select locations across different junctions/corridors."
        )

    traffic_snapshot = get_live_traffic_for_city(city_id="bengaluru", db=db)
    graph = _build_bengaluru_graph(traffic_snapshot)

    if not nx.has_path(graph, o_node, d_node):
        return {
            "city": "bengaluru",
            "origin": orig_info,
            "destination": dest_info,
            "mode": "DISCONNECTED",
            "is_live": False,
            "is_demonstration": True,
            "routing_source": "Local Bengaluru Corridor Graph (NetworkX)",
            "routes": [],
            "recommendation_note": "No connected road path exists between the selected junctions.",
        }

    candidate_paths = list(
        islice(nx.shortest_simple_paths(graph, o_node, d_node, weight="travel_time_sec"), 3)
    )

    route_colors = ["#22c55e", "#38bdf8", "#a855f7"]
    routes_formatted = []
    severity_rank = {"LOW": 1, "MODERATE": 2, "HEAVY": 3, "SEVERE": 4, "UNAVAILABLE": 0}

    for idx, path in enumerate(candidate_paths):
        total_dist_m = 0.0
        total_time_sec = 0.0
        total_ff_sec = 0.0
        has_all_metrics = True
        polyline_coords: List[List[float]] = []
        segments_info = []
        worst_sev = "UNAVAILABLE"

        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]
            edge = graph[u][v]
            total_dist_m += edge["distance_m"]
            total_time_sec += edge["travel_time_sec"]
            total_ff_sec += edge["free_flow_sec"]
            if not edge["has_traffic_metric"]:
                has_all_metrics = False
            if severity_rank.get(edge["congestion_level"], 0) > severity_rank.get(worst_sev, 0):
                worst_sev = edge["congestion_level"]

            for pt in edge["waypoints"]:
                if not polyline_coords or polyline_coords[-1] != pt:
                    polyline_coords.append(pt)

            segments_info.append({
                "road_id": edge["road_id"],
                "road_name": edge["road_name"],
                "from": BENGALURU_NODES[u]["name"],
                "to": BENGALURU_NODES[v]["name"],
                "distance_m": round(edge["distance_m"]),
                "estimated_travel_time_sec": edge["travel_time_sec"],
                "expected_delay_sec": edge["expected_delay_sec"],
                "current_speed_kmh": edge["current_speed_kmh"],
                "congestion_level": edge["congestion_level"],
                "color_code": edge["color_code"],
            })

        expected_delay_sec = round(max(0.0, total_time_sec - total_ff_sec), 1)
        avg_speed = round((total_dist_m / 1000.0) / (total_time_sec / 3600.0), 1) if total_time_sec > 0 else None

        label = "Best Recommended Route" if idx == 0 else f"Alternative Route {idx}"
        routes_formatted.append({
            "route_rank": idx + 1,
            "label": label,
            "path_nodes": path,
            "node_names": [BENGALURU_NODES[n]["name"] for n in path],
            "distance_m": round(total_dist_m),
            "distance_km": round(total_dist_m / 1000.0, 2),
            "estimated_travel_time_sec": round(total_time_sec, 1),
            "estimated_travel_time_min": round(total_time_sec / 60.0, 1),
            "expected_delay_sec": expected_delay_sec if has_all_metrics else None,
            "expected_delay_min": round(expected_delay_sec / 60.0, 1) if has_all_metrics else None,
            "avg_speed_kmh": avg_speed,
            "overall_congestion": worst_sev if has_all_metrics else f"{worst_sev} (Partial Coverage)",
            "route_color": route_colors[idx % len(route_colors)],
            "coordinates": polyline_coords,
            "segments": segments_info,
            "source": "Local Connected Bengaluru Corridor Graph (Project Algorithm + Demo Speed Weights)",
            "is_live": False,
            "is_demonstration": True,
        })

    # Build clear recommendation explanation comparing best route vs alternatives
    best = routes_formatted[0]
    if len(routes_formatted) > 1:
        alt1 = routes_formatted[1]
        diff_min = round((alt1["estimated_travel_time_sec"] - best["estimated_travel_time_sec"]) / 60.0, 1)
        note = (
            f"Recommended path ({best['node_names'][0]} → ... → {best['node_names'][-1]}) "
            f"covers {best['distance_km']} km in ~{best['estimated_travel_time_min']} min "
            f"(saving ~{max(0.0, diff_min)} min over Alternative 1 under current traffic weights)."
        )
    else:
        note = (
            f"Single connected corridor path found: {best['distance_km']} km, "
            f"~{best['estimated_travel_time_min']} min."
        )

    return {
        "city": "bengaluru",
        "origin": orig_info,
        "destination": dest_info,
        "mode": "LOCAL_GRAPH_DEMONSTRATION",
        "is_live": False,
        "is_demonstration": True,
        "routing_source": "Project Algorithm (NetworkX Traffic-Weighted Connected Graph — Demo Mode)",
        "routes": routes_formatted,
        "recommendation_note": note,
    }
