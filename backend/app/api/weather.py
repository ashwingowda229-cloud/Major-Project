"""
Live Weather Information Endpoint (Open-Meteo Integration).
"""

from fastapi import APIRouter, Query
from backend.app.services.weather_service import get_weather_data

router = APIRouter(prefix="/api/weather", tags=["Weather Integration"])


@router.get("/current")
def get_current_weather(
    lat: float = Query(default=12.9716, description="Latitude (defaults to Bengaluru)"),
    lon: float = Query(default=77.5946, description="Longitude (defaults to Bengaluru)"),
):
    """
    Fetches real-time weather metrics from Open-Meteo API.
    Calculates safety advisories and capacity reduction factors on traffic flow.
    """
    return get_weather_data(latitude=lat, longitude=lon)
