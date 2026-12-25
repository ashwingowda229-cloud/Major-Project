"""
Provider-Independent Live Traffic Integration Layer
Supports:
1. TomTomTrafficProvider (Road-segment Flow API + Traffic-aware Routing API)
2. MapplsTrafficProvider (OAuth2 Token + Traffic-aware Routing API for India)
3. DemoTrafficProvider (Explicitly labelled Demonstration Mode when API keys are absent)

Never exposes API keys to the frontend and never fabricates live traffic measurements.
"""

import time
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import requests

from backend.app.config import (
    TRAFFIC_PROVIDER,
    TOMTOM_API_KEY,
    MAPPLS_CLIENT_ID,
    MAPPLS_CLIENT_SECRET,
)

logger = logging.getLogger(__name__)

CONGESTION_COLOR_MAP = {
    "LOW": "#22c55e",         # Green
    "MODERATE": "#eab308",    # Yellow
    "HEAVY": "#f97316",       # Orange
    "SEVERE": "#ef4444",      # Red
    "UNAVAILABLE": "#9ca3af", # Grey
}


def classify_speed_ratio(current_speed: Optional[float], free_flow_speed: Optional[float]) -> Dict[str, str]:
    """
    Classifies road congestion strictly from observed speed / free-flow ratio.
    If either value is unavailable, returns UNAVAILABLE (Grey).
    """
    if current_speed is None or free_flow_speed is None or free_flow_speed <= 0:
        return {
            "congestion_level": "UNAVAILABLE",
            "congestion_label": "Traffic Information Unavailable",
            "color_code": CONGESTION_COLOR_MAP["UNAVAILABLE"],
        }

    ratio = current_speed / free_flow_speed
    if ratio >= 0.75:
        return {
            "congestion_level": "LOW",
            "congestion_label": "Low Traffic",
            "color_code": CONGESTION_COLOR_MAP["LOW"],
        }
    elif ratio >= 0.50:
        return {
            "congestion_level": "MODERATE",
            "congestion_label": "Moderate Traffic",
            "color_code": CONGESTION_COLOR_MAP["MODERATE"],
        }
    elif ratio >= 0.30:
        return {
            "congestion_level": "HEAVY",
            "congestion_label": "Heavy Traffic",
            "color_code": CONGESTION_COLOR_MAP["HEAVY"],
        }
    else:
        return {
            "congestion_level": "SEVERE",
            "congestion_label": "Severe Congestion",
            "color_code": CONGESTION_COLOR_MAP["SEVERE"],
        }


class BaseTrafficProvider(ABC):
    provider_id: str = "base"
    provider_name: str = "Base Provider"
    is_live: bool = False

    @abstractmethod
    def get_capabilities(self) -> Dict[str, Any]:
        pass

    @abstractmethod
    def fetch_segment_flow(
        self,
        road_id: str,
        road_name: str,
        midpoint_lat: float,
        midpoint_lon: float,
        free_flow_hint_kmh: Optional[float] = None,
        demo_ratio: Optional[float] = None,
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    def fetch_routes(
        self,
        orig_lat: float,
        orig_lon: float,
        dest_lat: float,
        dest_lon: float,
        max_alternatives: int = 2,
    ) -> Dict[str, Any]:
        pass


class TomTomTrafficProvider(BaseTrafficProvider):
    """
    TomTom Traffic Flow Segment v4 & Routing v1 adapter.
    Compatible with Leaflet/OSM rendering (with attribution) and free developer tier.
    """

    provider_id = "tomtom"
    provider_name = "TomTom Traffic Flow API"
    is_live = True

    def __init__(self, api_key: str, timeout_sec: float = 6.0):
        self.api_key = api_key
        self.timeout_sec = timeout_sec

    def get_capabilities(self) -> Dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "provider_name": self.provider_name,
            "is_live": True,
            "credentials_configured": bool(self.api_key),
            "supports_segment_speed": True,
            "supports_traffic_routing": True,
            "licensing_note": "Permits custom map layers (Leaflet/OSM) with TomTom attribution.",
        }

    def fetch_segment_flow(
        self,
        road_id: str,
        road_name: str,
        midpoint_lat: float,
        midpoint_lon: float,
        free_flow_hint_kmh: Optional[float] = None,
        demo_ratio: Optional[float] = None,
    ) -> Dict[str, Any]:
        now_iso = datetime.now(timezone.utc).isoformat()
        url = "https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json"
        params = {
            "key": self.api_key,
            "point": f"{midpoint_lat},{midpoint_lon}",
            "unit": "kmph",
        }
        try:
            resp = requests.get(url, params=params, timeout=self.timeout_sec)
            if resp.status_code == 429:
                return self._unavailable(road_id, road_name, now_iso, "TomTom API rate limit (HTTP 429) exceeded")
            if resp.status_code != 200:
                return self._unavailable(road_id, road_name, now_iso, f"TomTom HTTP {resp.status_code}")

            payload = resp.json()
            seg = payload.get("flowSegmentData")
            if not seg:
                return self._unavailable(road_id, road_name, now_iso, "Missing flowSegmentData in TomTom response")

            current_speed = seg.get("currentSpeed")
            free_flow = seg.get("freeFlowSpeed")
            curr_tt = seg.get("currentTravelTime")
            free_tt = seg.get("freeFlowTravelTime")
            classification = classify_speed_ratio(current_speed, free_flow)

            return {
                "road_id": road_id,
                "road_name": road_name,
                "provider": self.provider_id,
                "data_source": self.provider_name,
                "is_live": True,
                "is_demonstration": False,
                "current_speed_kmh": round(float(current_speed), 1) if current_speed is not None else None,
                "free_flow_speed_kmh": round(float(free_flow), 1) if free_flow is not None else None,
                "travel_time_sec": round(float(curr_tt), 1) if curr_tt is not None else None,
                "free_flow_travel_time_sec": round(float(free_tt), 1) if free_tt is not None else None,
                "expected_delay_sec": round(max(0.0, float(curr_tt) - float(free_tt)), 1)
                if curr_tt is not None and free_tt is not None else None,
                "confidence": seg.get("confidence"),
                "road_closure": bool(seg.get("roadClosure", False)),
                "observed_at": now_iso,
                "status": "OK",
                "error_detail": None,
                **classification,
            }
        except requests.Timeout:
            return self._unavailable(road_id, road_name, now_iso, "TomTom API request timed out")
        except Exception as exc:
            logger.warning("TomTom segment request error for %s: %s", road_id, exc)
            return self._unavailable(road_id, road_name, now_iso, f"TomTom API error: {exc}")

    def fetch_routes(
        self,
        orig_lat: float,
        orig_lon: float,
        dest_lat: float,
        dest_lon: float,
        max_alternatives: int = 2,
    ) -> Dict[str, Any]:
        url = (
            f"https://api.tomtom.com/routing/1/calculateRoute/"
            f"{orig_lat},{orig_lon}:{dest_lat},{dest_lon}/json"
        )
        params = {
            "key": self.api_key,
            "traffic": "true",
            "travelMode": "car",
            "maxAlternatives": max_alternatives,
            "routeType": "fastest",
        }
        try:
            resp = requests.get(url, params=params, timeout=self.timeout_sec)
            if resp.status_code != 200:
                return {"available": False, "error": f"TomTom Routing HTTP {resp.status_code}", "routes": []}
            data = resp.json()
            raw_routes = data.get("routes", [])
            parsed = []
            for idx, r in enumerate(raw_routes):
                summary = r.get("summary", {})
                pts = []
                for leg in r.get("legs", []):
                    for p in leg.get("points", []):
                        pts.append([p["latitude"], p["longitude"]])
                dist_m = float(summary.get("lengthInMeters", 0))
                tt_sec = float(summary.get("travelTimeInSeconds", 0))
                delay_sec = summary.get("trafficDelayInSeconds")
                avg_speed = round((dist_m / 1000.0) / (tt_sec / 3600.0), 1) if tt_sec > 0 else None
                parsed.append({
                    "route_rank": idx + 1,
                    "label": "Best Live Traffic Route" if idx == 0 else f"Alternative Route {idx}",
                    "distance_m": round(dist_m, 1),
                    "estimated_travel_time_sec": round(tt_sec, 1),
                    "estimated_travel_time_min": round(tt_sec / 60.0, 1),
                    "expected_delay_sec": round(float(delay_sec), 1) if delay_sec is not None else None,
                    "avg_speed_kmh": avg_speed,
                    "coordinates": pts,
                    "source": "TomTom Live Traffic Routing API",
                    "is_live": True,
                })
            return {"available": len(parsed) > 0, "routes": parsed, "error": None}
        except Exception as exc:
            return {"available": False, "error": str(exc), "routes": []}

    def _unavailable(self, road_id: str, road_name: str, observed_at: str, reason: str) -> Dict[str, Any]:
        return {
            "road_id": road_id,
            "road_name": road_name,
            "provider": self.provider_id,
            "data_source": self.provider_name,
            "is_live": False,
            "is_demonstration": False,
            "current_speed_kmh": None,
            "free_flow_speed_kmh": None,
            "travel_time_sec": None,
            "free_flow_travel_time_sec": None,
            "expected_delay_sec": None,
            "congestion_level": "UNAVAILABLE",
            "congestion_label": "Traffic Information Unavailable",
            "color_code": CONGESTION_COLOR_MAP["UNAVAILABLE"],
            "observed_at": observed_at,
            "status": "UNAVAILABLE",
            "error_detail": reason,
        }


class MapplsTrafficProvider(BaseTrafficProvider):
    """
    Mappls (MapmyIndia) OAuth2 + Traffic-Aware Routing (route_eta) adapter.
    Note: Mappls public REST exposes traffic-aware route ETAs cleanly; raw per-point
    speed tiles/segments require specialized enterprise access, so segment lookups
    honestly report UNAVAILABLE if not directly returned.
    """

    provider_id = "mappls"
    provider_name = "Mappls (MapmyIndia) API"
    is_live = True

    def __init__(self, client_id: str, client_secret: str, timeout_sec: float = 6.0):
        self.client_id = client_id
        self.client_secret = client_secret
        self.timeout_sec = timeout_sec
        self._cached_token: Optional[str] = None
        self._token_expiry: float = 0.0

    def _get_access_token(self) -> Optional[str]:
        now = time.time()
        if self._cached_token and now < self._token_expiry - 60:
            return self._cached_token
        try:
            resp = requests.post(
                "https://outpost.mappls.com/api/security/oauth/token",
                data={
                    "grant_type": "client_credentials",
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                },
                timeout=self.timeout_sec,
            )
            if resp.status_code == 200:
                data = resp.json()
                self._cached_token = data.get("access_token")
                expires_in = int(data.get("expires_in", 3600))
                self._token_expiry = now + expires_in
                return self._cached_token
        except Exception as exc:
            logger.warning("Mappls OAuth2 token acquisition failed: %s", exc)
        return None

    def get_capabilities(self) -> Dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "provider_name": self.provider_name,
            "is_live": True,
            "credentials_configured": bool(self.client_id and self.client_secret),
            "supports_segment_speed": False,
            "supports_traffic_routing": True,
            "licensing_note": "India-native Mappls OAuth2 REST API (route_eta traffic ETAs; raw segment speeds require enterprise tier).",
        }

    def fetch_segment_flow(
        self,
        road_id: str,
        road_name: str,
        midpoint_lat: float,
        midpoint_lon: float,
        free_flow_hint_kmh: Optional[float] = None,
        demo_ratio: Optional[float] = None,
    ) -> Dict[str, Any]:
        # Mappls route_eta provides route travel times rather than single-coordinate flow speeds
        return {
            "road_id": road_id,
            "road_name": road_name,
            "provider": self.provider_id,
            "data_source": self.provider_name,
            "is_live": False,
            "is_demonstration": False,
            "current_speed_kmh": None,
            "free_flow_speed_kmh": None,
            "travel_time_sec": None,
            "free_flow_travel_time_sec": None,
            "expected_delay_sec": None,
            "congestion_level": "UNAVAILABLE",
            "congestion_label": "Segment Speed Unavailable on Mappls Standard Tier",
            "color_code": CONGESTION_COLOR_MAP["UNAVAILABLE"],
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "status": "UNAVAILABLE",
            "error_detail": "Mappls public REST provides route_eta routing rather than raw flowSegmentData speeds.",
        }

    def fetch_routes(
        self,
        orig_lat: float,
        orig_lon: float,
        dest_lat: float,
        dest_lon: float,
        max_alternatives: int = 2,
    ) -> Dict[str, Any]:
        token = self._get_access_token()
        if not token:
            return {"available": False, "error": "Mappls OAuth2 token unavailable", "routes": []}

        url = (
            f"https://route.mappls.com/route/direction/route_eta/driving/"
            f"{orig_lon},{orig_lat};{dest_lon},{dest_lat}"
        )
        params = {
            "alternatives": "true",
            "geometries": "geojson",
            "overview": "full",
        }
        headers = {"Authorization": f"Bearer {token}"}
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=self.timeout_sec)
            if resp.status_code != 200:
                return {"available": False, "error": f"Mappls Routing HTTP {resp.status_code}", "routes": []}
            data = resp.json()
            raw_routes = data.get("routes", [])[: 1 + max_alternatives]
            parsed = []
            for idx, r in enumerate(raw_routes):
                geom = r.get("geometry", {})
                coords = [[c[1], c[0]] for c in geom.get("coordinates", [])] if isinstance(geom, dict) else []
                dist_m = float(r.get("distance", 0))
                tt_sec = float(r.get("duration", 0))
                parsed.append({
                    "route_rank": idx + 1,
                    "label": "Best Mappls ETA Route" if idx == 0 else f"Alternative Route {idx}",
                    "distance_m": round(dist_m, 1),
                    "estimated_travel_time_sec": round(tt_sec, 1),
                    "estimated_travel_time_min": round(tt_sec / 60.0, 1),
                    "expected_delay_sec": None,  # Mappls route_eta returns total duration cleanly
                    "avg_speed_kmh": round((dist_m / 1000.0) / (tt_sec / 3600.0), 1) if tt_sec > 0 else None,
                    "coordinates": coords,
                    "source": "Mappls route_eta Traffic API",
                    "is_live": True,
                })
            return {"available": len(parsed) > 0, "routes": parsed, "error": None}
        except Exception as exc:
            return {"available": False, "error": str(exc), "routes": []}


class DemoTrafficProvider(BaseTrafficProvider):
    """
    Clearly labelled Demonstration Mode provider used ONLY when live API keys
    are absent. Never presents demonstration profiles as live traffic.
    """

    provider_id = "demo"
    provider_name = "Demonstration Mode (No Live API Credentials)"
    is_live = False

    def __init__(self, reason: str = "Live traffic API credentials not configured in backend .env"):
        self.reason = reason

    def get_capabilities(self) -> Dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "provider_name": self.provider_name,
            "is_live": False,
            "credentials_configured": False,
            "supports_segment_speed": False,
            "supports_traffic_routing": False,
            "note": self.reason,
        }

    def fetch_segment_flow(
        self,
        road_id: str,
        road_name: str,
        midpoint_lat: float,
        midpoint_lon: float,
        free_flow_hint_kmh: Optional[float] = None,
        demo_ratio: Optional[float] = None,
    ) -> Dict[str, Any]:
        now_iso = datetime.now(timezone.utc).isoformat()
        if demo_ratio is None or free_flow_hint_kmh is None:
            return {
                "road_id": road_id,
                "road_name": road_name,
                "provider": self.provider_id,
                "data_source": self.provider_name,
                "is_live": False,
                "is_demonstration": True,
                "current_speed_kmh": None,
                "free_flow_speed_kmh": free_flow_hint_kmh,
                "travel_time_sec": None,
                "free_flow_travel_time_sec": None,
                "expected_delay_sec": None,
                "congestion_level": "UNAVAILABLE",
                "congestion_label": "Traffic Information Unavailable (Demo Coverage Gap)",
                "color_code": CONGESTION_COLOR_MAP["UNAVAILABLE"],
                "observed_at": now_iso,
                "status": "UNAVAILABLE",
                "error_detail": self.reason,
            }

        # Deterministic time-of-day modulation for realistic demonstration visualization
        hour_ist = (datetime.now(timezone.utc).hour + 5) % 24
        peak_factor = 0.85 if (8 <= hour_ist <= 11 or 17 <= hour_ist <= 21) else 1.08
        effective_ratio = max(0.18, min(0.95, demo_ratio * peak_factor))

        curr_speed = round(free_flow_hint_kmh * effective_ratio, 1)
        classification = classify_speed_ratio(curr_speed, free_flow_hint_kmh)

        return {
            "road_id": road_id,
            "road_name": road_name,
            "provider": self.provider_id,
            "data_source": self.provider_name,
            "is_live": False,
            "is_demonstration": True,
            "current_speed_kmh": curr_speed,
            "free_flow_speed_kmh": round(free_flow_hint_kmh, 1),
            "travel_time_sec": None,  # Travel time calculated per link length by traffic_data_service
            "free_flow_travel_time_sec": None,
            "expected_delay_sec": None,
            "congestion_level": classification["congestion_level"],
            "congestion_label": f"{classification['congestion_label']} (Demo)",
            "color_code": classification["color_code"],
            "observed_at": now_iso,
            "status": "DEMO_MODE",
            "error_detail": None,
        }

    def fetch_routes(
        self,
        orig_lat: float,
        orig_lon: float,
        dest_lat: float,
        dest_lon: float,
        max_alternatives: int = 2,
    ) -> Dict[str, Any]:
        return {
            "available": False,
            "error": "Live routing provider disabled in Demonstration Mode; using local connected corridor graph.",
            "routes": [],
        }


def get_traffic_provider(provider_override: Optional[str] = None) -> BaseTrafficProvider:
    """
    Selects the configured provider from backend environment variables.
    Falls back cleanly to explicitly labelled DemoTrafficProvider if keys are missing.
    """
    choice = (provider_override or TRAFFIC_PROVIDER or "demo").strip().lower()

    if choice == "tomtom":
        if TOMTOM_API_KEY:
            return TomTomTrafficProvider(api_key=TOMTOM_API_KEY)
        return DemoTrafficProvider("TRAFFIC_PROVIDER=tomtom selected, but TOMTOM_API_KEY is missing.")

    if choice == "mappls":
        if MAPPLS_CLIENT_ID and MAPPLS_CLIENT_SECRET:
            return MapplsTrafficProvider(client_id=MAPPLS_CLIENT_ID, client_secret=MAPPLS_CLIENT_SECRET)
        return DemoTrafficProvider("TRAFFIC_PROVIDER=mappls selected, but MAPPLS_CLIENT_ID / MAPPLS_CLIENT_SECRET are missing.")

    return DemoTrafficProvider("Running in Demonstration Mode (set TRAFFIC_PROVIDER & API keys in backend/.env for live feeds).")
