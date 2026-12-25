"""
Traffic Data Normalization, Caching & Persistence Service
Retrieves traffic from the configured TrafficProvider (TomTom / Mappls / Demo),
computes reliable metrics where supported, marks missing metrics honestly as None/Unavailable,
and persists observations to SQLite (data/traffic_project.db).
"""

import math
import time
import json
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from backend.app.models.db_models import RoadSegment, TrafficObservation
from backend.app.services.city_registry import (
    get_city_info,
    BENGALURU_ROAD_SEGMENTS,
    BENGALURU_NODES,
)
from backend.app.services.traffic_provider import (
    get_traffic_provider,
    CONGESTION_COLOR_MAP,
)

# Short-lived in-memory snapshot cache to respect API rate limits (60s TTL)
_LIVE_CACHE: Dict[str, Any] = {}
LIVE_CACHE_TTL_SEC = 60


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def sync_city_roads_to_db(db: Session, city_id: str = "bengaluru") -> None:
    """Ensures verified city road segments exist in road_segments table without duplicates."""
    if city_id != "bengaluru":
        return
    for seg in BENGALURU_ROAD_SEGMENTS:
        existing = db.query(RoadSegment).filter_by(road_id=seg["road_id"]).first()
        if not existing:
            start = seg["waypoints"][0]
            end = seg["waypoints"][-1]
            db.add(RoadSegment(
                road_id=seg["road_id"],
                city_id="bengaluru",
                road_name=seg["road_name"],
                area_name=seg["area_name"],
                start_lat=start[0],
                start_lon=start[1],
                end_lat=end[0],
                end_lon=end[1],
                road_class=seg["road_class"],
                speed_limit_kmh=seg["free_flow_speed_kmh"],
                data_source="Verified Bengaluru Corridor Directory",
            ))
    db.commit()


def get_live_traffic_for_city(
    city_id: str = "bengaluru",
    db: Optional[Session] = None,
    force_refresh: bool = False,
    provider_override: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Retrieves normalized road-segment traffic across the requested city.
    Uses configured live API if credentials exist, or clearly labelled Demonstration Mode.
    For Phase-2 cities without verified road geometry yet, returns honest UNAVAILABLE coverage.
    """
    city = get_city_info(city_id)
    cid = city["city_id"]
    now = time.time()

    cache_key = f"{cid}_{provider_override or 'env'}"
    if not force_refresh and cache_key in _LIVE_CACHE:
        cached = _LIVE_CACHE[cache_key]
        if now - cached["cached_at"] < LIVE_CACHE_TTL_SEC:
            return cached["data"]

    provider = get_traffic_provider(provider_override=provider_override)
    caps = provider.get_capabilities()

    if cid != "bengaluru":
        payload = {
            "city": city,
            "mode": "UNAVAILABLE" if not provider.is_live else "PHASE2_UNVERIFIED",
            "is_live": False,
            "is_demonstration": not provider.is_live,
            "provider": provider.provider_id,
            "data_source": provider.provider_name,
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "coverage_message": (
                f"{city['name']} is registered for Phase 2 India-wide expansion. "
                "Local road corridors and live traffic feeds have not yet been validated for this city."
            ),
            "summary": {
                "total_roads": 0,
                "live_or_demo_available": 0,
                "unavailable_count": 0,
                "avg_speed_kmh": None,
                "congestion_breakdown": {"LOW": 0, "MODERATE": 0, "HEAVY": 0, "SEVERE": 0, "UNAVAILABLE": 0},
            },
            "roads": [],
            "junctions": [],
        }
        return payload

    if db is not None:
        sync_city_roads_to_db(db, cid)

    roads_out: List[Dict[str, Any]] = []
    speeds: List[float] = []
    breakdown = {"LOW": 0, "MODERATE": 0, "HEAVY": 0, "SEVERE": 0, "UNAVAILABLE": 0}

    for seg in BENGALURU_ROAD_SEGMENTS:
        mid_idx = len(seg["waypoints"]) // 2
        mid_lat, mid_lon = seg["waypoints"][mid_idx]
        flow = provider.fetch_segment_flow(
            road_id=seg["road_id"],
            road_name=seg["road_name"],
            midpoint_lat=mid_lat,
            midpoint_lon=mid_lon,
            free_flow_hint_kmh=seg["free_flow_speed_kmh"],
            demo_ratio=seg.get("demo_ratio"),
        )

        # Calculate link travel time cleanly from distance & observed speed ONLY when speed is available
        curr_speed = flow.get("current_speed_kmh")
        free_speed = flow.get("free_flow_speed_kmh") or seg["free_flow_speed_kmh"]
        travel_time_sec = flow.get("travel_time_sec")
        free_tt_sec = flow.get("free_flow_travel_time_sec")

        if curr_speed and curr_speed > 0 and travel_time_sec is None:
            travel_time_sec = round((seg["distance_m"] / 1000.0) / curr_speed * 3600.0, 1)
        if free_speed and free_speed > 0 and free_tt_sec is None:
            free_tt_sec = round((seg["distance_m"] / 1000.0) / free_speed * 3600.0, 1)

        expected_delay_sec = (
            round(max(0.0, travel_time_sec - free_tt_sec), 1)
            if (travel_time_sec is not None and free_tt_sec is not None)
            else None
        )

        # Traffic density proxy (veh/km/lane) only derived reliably if speed & Greenshields-bound applies;
        # we omit fabricated vehicle counts and report density explicitly as unavailable unless measured.
        cong_level = flow.get("congestion_level", "UNAVAILABLE")
        breakdown[cong_level] = breakdown.get(cong_level, 0) + 1
        if curr_speed is not None:
            speeds.append(curr_speed)

        road_record = {
            "road_id": seg["road_id"],
            "road_name": seg["road_name"],
            "area_name": seg["area_name"],
            "city_id": cid,
            "from_node": seg["from_node"],
            "to_node": seg["to_node"],
            "distance_m": seg["distance_m"],
            "road_class": seg["road_class"],
            "coordinates": seg["waypoints"],
            "midpoint": {"latitude": mid_lat, "longitude": mid_lon},
            "current_speed_kmh": curr_speed,
            "free_flow_speed_kmh": free_speed if curr_speed is not None else None,
            "travel_time_sec": travel_time_sec,
            "expected_delay_sec": expected_delay_sec,
            "traffic_density": None,  # Not returned by segment speed APIs; shown honestly as Unavailable
            "congestion_level": cong_level,
            "congestion_label": flow.get("congestion_label", "Traffic Information Unavailable"),
            "color_code": flow.get("color_code", CONGESTION_COLOR_MAP["UNAVAILABLE"]),
            "is_live": bool(flow.get("is_live", False)),
            "is_demonstration": bool(flow.get("is_demonstration", not provider.is_live)),
            "provider": flow.get("provider", provider.provider_id),
            "data_source": flow.get("data_source", provider.provider_name),
            "observed_at": flow.get("observed_at"),
            "error_detail": flow.get("error_detail"),
        }
        roads_out.append(road_record)

        # Persist observation into SQLite safely
        if db is not None:
            db.add(TrafficObservation(
                city_id=cid,
                road_id=seg["road_id"],
                road_name=seg["road_name"],
                provider=road_record["provider"],
                is_demonstration=road_record["is_demonstration"],
                current_speed_kmh=road_record["current_speed_kmh"],
                free_flow_speed_kmh=road_record["free_flow_speed_kmh"],
                travel_time_sec=road_record["travel_time_sec"],
                congestion_level=road_record["congestion_level"],
                color_code=road_record["color_code"],
                data_source=road_record["data_source"],
                raw_payload_json=json.dumps({"error_detail": road_record["error_detail"]})
                if road_record["error_detail"] else None,
            ))

    if db is not None:
        db.commit()

    # Build junction summaries from connected outbound/inbound segments
    junctions_out = []
    for nid, node in BENGALURU_NODES.items():
        adj = [r for r in roads_out if r["from_node"] == nid or r["to_node"] == nid]
        adj_valid = [r for r in adj if r["current_speed_kmh"] is not None]
        if adj_valid:
            avg_spd = round(sum(r["current_speed_kmh"] for r in adj_valid) / len(adj_valid), 1)
            # Pick worst congestion among adjacent segments
            severity_rank = {"SEVERE": 4, "HEAVY": 3, "MODERATE": 2, "LOW": 1, "UNAVAILABLE": 0}
            worst = max(adj_valid, key=lambda r: severity_rank.get(r["congestion_level"], 0))
            j_level = worst["congestion_level"]
            j_color = worst["color_code"]
        else:
            avg_spd = None
            j_level = "UNAVAILABLE"
            j_color = CONGESTION_COLOR_MAP["UNAVAILABLE"]

        junctions_out.append({
            "id": nid,
            "name": node["name"],
            "area": node["area"],
            "latitude": node["lat"],
            "longitude": node["lon"],
            "avg_speed_kmh": avg_spd,
            "congestion_level": j_level,
            "marker_color": j_color,
            "connected_roads_count": len(adj),
            "is_live": provider.is_live and len(adj_valid) > 0,
            "is_demonstration": not provider.is_live,
            "data_source": provider.provider_name,
        })

    has_live_segments = any(r["is_live"] for r in roads_out)
    payload = {
        "city": city,
        "mode": "LIVE" if has_live_segments else ("DEMONSTRATION" if not provider.is_live else "UNAVAILABLE"),
        "is_live": has_live_segments,
        "is_demonstration": not provider.is_live,
        "provider": provider.provider_id,
        "provider_capabilities": caps,
        "data_source": provider.provider_name,
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "coverage_message": (
            "Receiving live road-segment traffic updates."
            if has_live_segments
            else "Demonstration Mode active (API credentials not configured). Simulated traffic profiles are clearly labelled and NEVER presented as live traffic. Grey segments represent unavailable coverage."
        ),
        "summary": {
            "total_roads": len(roads_out),
            "available_roads": len(speeds),
            "unavailable_roads": breakdown.get("UNAVAILABLE", 0),
            "avg_speed_kmh": round(sum(speeds) / len(speeds), 1) if speeds else None,
            "congestion_breakdown": breakdown,
        },
        "roads": roads_out,
        "junctions": junctions_out,
    }

    _LIVE_CACHE[cache_key] = {"data": payload, "cached_at": now}
    return payload


def get_traffic_by_area(
    area_query: Optional[str] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    radius_km: float = 5.0,
    city_id: str = "bengaluru",
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    """Filters city traffic snapshot by area text or geographic radius."""
    snapshot = get_live_traffic_for_city(city_id=city_id, db=db)
    roads = snapshot["roads"]

    if area_query:
        q = area_query.strip().lower()
        filtered = [
            r for r in roads
            if q in r["road_name"].lower() or q in r["area_name"].lower() or q in r["road_id"].lower()
        ]
    elif lat is not None and lon is not None:
        filtered = [
            r for r in roads
            if _haversine_km(lat, lon, r["midpoint"]["latitude"], r["midpoint"]["longitude"]) <= radius_km
        ]
    else:
        filtered = roads

    avail_speeds = [r["current_speed_kmh"] for r in filtered if r["current_speed_kmh"] is not None]
    return {
        "city": snapshot["city"]["city_id"],
        "area_query": area_query,
        "coordinates": {"lat": lat, "lon": lon, "radius_km": radius_km} if lat is not None else None,
        "mode": snapshot["mode"],
        "is_live": snapshot["is_live"],
        "is_demonstration": snapshot["is_demonstration"],
        "data_source": snapshot["data_source"],
        "last_updated": snapshot["last_updated"],
        "matched_count": len(filtered),
        "avg_speed_kmh": round(sum(avail_speeds) / len(avail_speeds), 1) if avail_speeds else None,
        "roads": filtered,
    }


def get_road_details(
    road_id: str,
    city_id: str = "bengaluru",
    db: Optional[Session] = None,
) -> Optional[Dict[str, Any]]:
    """Returns detailed traffic and historical observation stats for an individual road."""
    snapshot = get_live_traffic_for_city(city_id=city_id, db=db)
    for r in snapshot["roads"]:
        if r["road_id"].lower() == road_id.strip().lower():
            recent_obs = []
            if db is not None:
                rows = (
                    db.query(TrafficObservation)
                    .filter(TrafficObservation.road_id == r["road_id"])
                    .order_by(TrafficObservation.observed_at.desc())
                    .limit(12)
                    .all()
                )
                recent_obs = [
                    {
                        "observed_at": o.observed_at.isoformat() if o.observed_at else None,
                        "speed_kmh": o.current_speed_kmh,
                        "congestion_level": o.congestion_level,
                        "is_demonstration": o.is_demonstration,
                    }
                    for o in rows
                ]
            return {
                **r,
                "recent_observations": recent_obs,
            }
    return None
