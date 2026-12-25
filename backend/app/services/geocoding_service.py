"""
Geocoding & Location Search Service
Supports Bengaluru (Phase 1) and India-wide cities (Phase 2).
Uses:
1. TomTom Search API (when TOMTOM_API_KEY is configured)
2. Verified Curated City Junction & Arterial Corridor Index (Bengaluru)
3. OpenStreetMap Nominatim Geocoding (keyless live fallback when online)
"""

import logging
from typing import Dict, Any, List
import requests

from backend.app.config import TRAFFIC_PROVIDER, TOMTOM_API_KEY
from backend.app.services.city_registry import (
    get_city_info,
    BENGALURU_NODES,
    BENGALURU_ROAD_SEGMENTS,
)

logger = logging.getLogger(__name__)


def search_locations(
    query: str,
    city_id: str = "bengaluru",
    limit: int = 8,
    use_external: bool = True,
) -> Dict[str, Any]:
    """
    Searches for streets, roads, junctions, areas, and landmarks in the selected city.
    Returns suggestions with coordinates, matched road_id (if on monitored corridor),
    and exact data source attribution.
    """
    city = get_city_info(city_id)
    q = (query or "").strip()
    q_lower = q.lower()

    results: List[Dict[str, Any]] = []
    seen_labels = set()

    # 1. Search verified Bengaluru corridor junctions & road segments
    if city["city_id"] == "bengaluru":
        for nid, node in BENGALURU_NODES.items():
            haystack = f"{node['name']} {node['area']} {nid}".lower()
            if not q_lower or q_lower in haystack:
                item = {
                    "id": nid,
                    "name": node["name"],
                    "display_name": f"{node['name']}, {node['area']}, Bengaluru",
                    "area": node["area"],
                    "latitude": node["lat"],
                    "longitude": node["lon"],
                    "type": "junction",
                    "city_id": "bengaluru",
                    "road_id": None,
                    "source": "Verified Bengaluru Junction Directory",
                }
                results.append(item)
                seen_labels.add(item["display_name"].lower())

        for seg in BENGALURU_ROAD_SEGMENTS:
            haystack = f"{seg['road_name']} {seg['area_name']} {seg['road_id']}".lower()
            if not q_lower or q_lower in haystack:
                mid_idx = len(seg["waypoints"]) // 2
                mid_lat, mid_lon = seg["waypoints"][mid_idx]
                item = {
                    "id": seg["road_id"],
                    "name": seg["road_name"],
                    "display_name": f"{seg['road_name']} ({seg['area_name']})",
                    "area": seg["area_name"],
                    "latitude": mid_lat,
                    "longitude": mid_lon,
                    "type": "road",
                    "city_id": "bengaluru",
                    "road_id": seg["road_id"],
                    "source": "Verified Bengaluru Corridor Directory",
                }
                if item["display_name"].lower() not in seen_labels:
                    results.append(item)
                    seen_labels.add(item["display_name"].lower())

    # 2. If user typed a specific query and external APIs are permitted, enrich with TomTom or OSM Nominatim
    if q and use_external and len(results) < limit:
        external_hits = []
        if TRAFFIC_PROVIDER == "tomtom" and TOMTOM_API_KEY:
            external_hits = _search_tomtom(q, city, limit=limit)
        if not external_hits:
            external_hits = _search_nominatim(q, city, limit=limit)

        for hit in external_hits:
            key = hit["display_name"].lower()
            if key not in seen_labels:
                results.append(hit)
                seen_labels.add(key)
            if len(results) >= limit:
                break

    return {
        "query": q,
        "city": city["city_id"],
        "city_name": city["name"],
        "count": len(results[:limit]),
        "results": results[:limit],
    }


def _search_tomtom(query: str, city: Dict[str, Any], limit: int = 6) -> List[Dict[str, Any]]:
    """Queries TomTom Search v2 API biased to the selected Indian city."""
    url = f"https://api.tomtom.com/search/2/search/{requests.utils.quote(query)}.json"
    params = {
        "key": TOMTOM_API_KEY,
        "countrySet": "IN",
        "lat": city["latitude"],
        "lon": city["longitude"],
        "radius": 35000,
        "limit": limit,
    }
    try:
        resp = requests.get(url, params=params, timeout=4.0)
        if resp.status_code != 200:
            return []
        data = resp.json()
        hits = []
        for idx, item in enumerate(data.get("results", [])):
            pos = item.get("position", {})
            addr = item.get("address", {})
            poi = item.get("poi", {})
            name = poi.get("name") or addr.get("streetName") or addr.get("freeformAddress") or query
            hits.append({
                "id": f"TT_{idx}_{round(pos.get('lat', 0), 4)}",
                "name": name,
                "display_name": addr.get("freeformAddress") or name,
                "area": addr.get("municipalitySubdivision") or addr.get("municipality") or city["name"],
                "latitude": float(pos.get("lat")),
                "longitude": float(pos.get("lon")),
                "type": item.get("type", "location").lower(),
                "city_id": city["city_id"],
                "road_id": None,
                "source": "TomTom Search API",
            })
        return hits
    except Exception as exc:
        logger.debug("TomTom search skipped/failed: %s", exc)
        return []


def _search_nominatim(query: str, city: Dict[str, Any], limit: int = 6) -> List[Dict[str, Any]]:
    """Queries OpenStreetMap Nominatim API cleanly within India."""
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        "q": f"{query}, {city['name']}, {city['country']}",
        "format": "jsonv2",
        "limit": limit,
        "addressdetails": 1,
    }
    headers = {"User-Agent": "SmartCityTrafficOptimization-BTechProject/1.0"}
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=4.0)
        if resp.status_code != 200:
            return []
        hits = []
        for item in resp.json():
            lat = float(item["lat"])
            lon = float(item["lon"])
            addr = item.get("address", {})
            short_name = (
                addr.get("road")
                or addr.get("suburb")
                or addr.get("neighbourhood")
                or item.get("display_name", "").split(",")[0]
            )
            hits.append({
                "id": f"OSM_{item.get('place_id')}",
                "name": short_name,
                "display_name": item.get("display_name", short_name),
                "area": addr.get("suburb") or addr.get("city_district") or city["name"],
                "latitude": lat,
                "longitude": lon,
                "type": item.get("type", "place"),
                "city_id": city["city_id"],
                "road_id": None,
                "source": "OpenStreetMap Nominatim Geocoder",
            })
        return hits
    except Exception as exc:
        logger.debug("Nominatim search offline/failed: %s", exc)
        return []
