"""
Traffic Analytics and Hotspot Detection Endpoints.
"""

from typing import Annotated
from fastapi import APIRouter, Query, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.config import DEFAULT_CITY
from backend.app.services.analytics_service import (
    get_traffic_analytics,
    get_smart_city_analytics_summary,
)
from backend.app.services.hotspot_detector import detect_hotspots

router = APIRouter(prefix="/api/analytics", tags=["Traffic Analytics & Hotspots"])


@router.get("/summary")
def get_analytics_summary(
    city: Annotated[str, Query()] = DEFAULT_CITY,
    db: Session = Depends(get_db),
):
    """Returns database-backed traffic, prediction, route, optimization & freshness analytics."""
    try:
        return get_smart_city_analytics_summary(city_id=city, db=db)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))


@router.get("/trends")
def get_trends():
    """Returns hourly, daily, monthly traffic profiles and distribution statistics."""
    return get_traffic_analytics()


@router.get("/hotspots")
def get_hotspots(hour: int = Query(default=17, ge=0, le=23)):
    """Returns detected congestion hotspots and severity classifications for the specified hour."""
    return detect_hotspots(time_filter_hour=hour)
