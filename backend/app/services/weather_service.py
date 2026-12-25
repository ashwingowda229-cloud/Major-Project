"""
Machine Learning-Based Traffic Flow Optimization in Smart Cities
Module 8: Weather Integration Service
Connects to Open-Meteo API for real-time and forecast weather data.
Handles network errors gracefully and computes weather impact on road friction/speeds.
"""

import time
import requests
from typing import Dict, Any

# In-memory weather cache to prevent unnecessary redundant external network calls
_WEATHER_CACHE: Dict[str, Any] = {}
CACHE_TTL_SECONDS = 600  # 10 minutes cache


def get_weather_data(latitude: float = 12.9716, longitude: float = 77.5946) -> Dict[str, Any]:
    """
    Fetches real-time weather metrics using the free Open-Meteo API.
    Does not require a paid API key.
    Includes fallback data for offline / network-restricted environments.
    """
    cache_key = f"{round(latitude, 3)}_{round(longitude, 3)}"
    now = time.time()

    if cache_key in _WEATHER_CACHE:
        cached_entry = _WEATHER_CACHE[cache_key]
        if now - cached_entry["cached_at"] < CACHE_TTL_SECONDS:
            return cached_entry["data"]

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": ["temperature_2m", "relative_humidity_2m", "precipitation", "rain", "weather_code", "wind_speed_10m"],
        "timezone": "auto"
    }

    try:
        response = requests.get(url, params=params, timeout=5)
        if response.status_code == 200:
            raw = response.json()
            current = raw.get("current", {})
            temp = float(current.get("temperature_2m", 18.0))
            rain = float(current.get("precipitation", 0.0))
            wind = float(current.get("wind_speed_10m", 5.0))
            humidity = float(current.get("relative_humidity_2m", 60.0))
            wcode = int(current.get("weather_code", 0))

            condition = _map_weather_code(wcode)
            impact = _calculate_traffic_impact(temp, rain, wind)

            result = {
                "source": "Open-Meteo Live API",
                "status": "online",
                "timestamp": current.get("time", time.strftime("%Y-%m-%d %H:%M:%S")),
                "latitude": latitude,
                "longitude": longitude,
                "temperature_celsius": round(temp, 1),
                "precipitation_mm": round(rain, 2),
                "humidity_percent": round(humidity, 1),
                "wind_speed_kmh": round(wind, 1),
                "condition": condition,
                "traffic_impact": impact,
            }

            _WEATHER_CACHE[cache_key] = {"data": result, "cached_at": now}
            return result
    except Exception as exc:
        print(f"[WeatherService] Live API request failed ({exc}). Using intelligent baseline fallback.")

    # Fallback response for offline or sandboxed execution
    fallback_temp = 24.5
    fallback_rain = 0.0
    impact = _calculate_traffic_impact(fallback_temp, fallback_rain, 8.0)
    return {
        "source": "Offline Weather Fallback Engine",
        "status": "fallback",
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "latitude": latitude,
        "longitude": longitude,
        "temperature_celsius": fallback_temp,
        "precipitation_mm": fallback_rain,
        "humidity_percent": 62.0,
        "wind_speed_kmh": 8.0,
        "condition": "Partly Cloudy",
        "traffic_impact": impact,
    }


def _map_weather_code(code: int) -> str:
    """WMO Weather interpretation codes."""
    if code == 0:
        return "Clear Sky"
    elif code in [1, 2, 3]:
        return "Partly Cloudy"
    elif code in [45, 48]:
        return "Foggy"
    elif code in [51, 53, 55, 61, 63, 65]:
        return "Rain / Drizzle"
    elif code in [71, 73, 75, 77, 85, 86]:
        return "Snow"
    elif code in [95, 96, 99]:
        return "Thunderstorm"
    return "Cloudy"


def _calculate_traffic_impact(temp: float, rain: float, wind: float) -> Dict[str, Any]:
    """
    Computes capacity and speed reduction factors based on Federal Highway Administration (FHWA) guidelines.
    Rain > 5mm/hr reduces capacity by ~8-14%.
    Freezing conditions (< 0 C) with precipitation reduce speeds by ~15-25%.
    """
    capacity_reduction_pct = 0.0
    speed_reduction_pct = 0.0
    advisory = "Normal driving conditions."

    if rain > 5.0:
        capacity_reduction_pct += 12.0
        speed_reduction_pct += 10.0
        advisory = "Moderate-to-heavy rain: Increased braking distance, lower road capacity."
    elif rain > 0.5:
        capacity_reduction_pct += 5.0
        speed_reduction_pct += 4.0
        advisory = "Light rain: Wet asphalt, maintain safe following distance."

    if temp <= 0.0:
        capacity_reduction_pct += 10.0
        speed_reduction_pct += 15.0
        advisory = "Freezing temperatures: Risk of black ice and reduced tire traction."

    if wind > 40.0:
        speed_reduction_pct += 6.0

    return {
        "capacity_reduction_percent": round(min(capacity_reduction_pct, 40.0), 1),
        "speed_reduction_percent": round(min(speed_reduction_pct, 40.0), 1),
        "safety_advisory": advisory,
    }
