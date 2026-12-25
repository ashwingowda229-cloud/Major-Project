"""
Intersection Management & Live Map Status Endpoints.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.models.db_models import Intersection
from backend.app.services.hotspot_detector import detect_hotspots

router = APIRouter(prefix="/api/intersections", tags=["Intersections & Live Map"])


@router.get("/")
def list_intersections(db: Session = Depends(get_db)):
    """Lists stationary intersection nodes with coordinates and approach definitions."""
    db_items = db.query(Intersection).all()
    if not db_items:
        # Return default smart city network
        return [
            {"id": "INT_01", "name": "Grand Ave & 5th St", "latitude": 44.9778, "longitude": -93.2650, "num_approaches": 4, "default_cycle_time": 120},
            {"id": "INT_02", "name": "Grand Ave & 8th St", "latitude": 44.9810, "longitude": -93.2680, "num_approaches": 4, "default_cycle_time": 120},
            {"id": "INT_03", "name": "Grand Ave & 12th St", "latitude": 44.9850, "longitude": -93.2720, "num_approaches": 4, "default_cycle_time": 120},
            {"id": "INT_04", "name": "Hennepin Ave & 5th St", "latitude": 44.9795, "longitude": -93.2725, "num_approaches": 4, "default_cycle_time": 120},
            {"id": "INT_05", "name": "Nicollet Mall & 8th St", "latitude": 44.9752, "longitude": -93.2710, "num_approaches": 4, "default_cycle_time": 120},
            {"id": "INT_06", "name": "2nd Ave & 12th St", "latitude": 44.9730, "longitude": -93.2760, "num_approaches": 4, "default_cycle_time": 120},
        ]
    return [
        {
            "id": i.id,
            "name": i.name,
            "latitude": i.latitude,
            "longitude": i.longitude,
            "num_approaches": i.num_approaches,
            "default_cycle_time": i.default_cycle_time,
        }
        for i in db_items
    ]


@router.get("/live-status")
def get_live_map_status(city: str = "bengaluru"):
    """
    Returns traffic status for map junctions in the requested city (defaults to Bengaluru).
    Uses traffic_data_service (Live API or explicitly labelled Demonstration Mode).
    """
    from backend.app.services.traffic_data_service import get_live_traffic_for_city

    snapshot = get_live_traffic_for_city(city_id=city)
    if snapshot["junctions"]:
        return snapshot["junctions"]

    # Fallback if Phase-2 city has no local corridor junctions yet
    return [
        {
            "id": city.upper(),
            "name": f"{snapshot['city']['name']} Center (Coverage Unavailable)",
            "latitude": snapshot["city"]["latitude"],
            "longitude": snapshot["city"]["longitude"],
            "avg_speed_kmh": None,
            "congestion_level": "UNAVAILABLE",
            "marker_color": "#9ca3af",
            "data_source": snapshot["data_source"],
            "is_live": False,
            "is_demonstration": snapshot["is_demonstration"],
        }
    ]
