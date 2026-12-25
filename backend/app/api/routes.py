"""
Congestion-Aware Route Recommendation Endpoints.
Supports both Bengaluru smart geocoded origin/destination routing (up to 3 connected routes)
and legacy intersection IDs for full backward compatibility.
"""

from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.config import DEFAULT_CITY
from backend.app.schemas.schemas import RouteRequest
from backend.app.services.route_recommender import RouteRecommender
from backend.app.services.route_optimizer import recommend_smart_routes
from backend.app.services.city_registry import BENGALURU_NODES
from backend.app.models.db_models import RouteRecommendation

router = APIRouter(prefix="/api/routes", tags=["Route Recommendation"])

_legacy_recommender = RouteRecommender()


@router.get("/intersections")
def get_route_nodes(city: Annotated[str, Query()] = DEFAULT_CITY):
    """Lists available verified corridor nodes for the selected city."""
    if (city or "bengaluru").strip().lower() == "bengaluru":
        return [
            {
                "id": nid,
                "name": meta["name"],
                "area": meta["area"],
                "latitude": meta["lat"],
                "longitude": meta["lon"],
            }
            for nid, meta in BENGALURU_NODES.items()
        ]
    return []


@router.post("/recommend")
def get_route_recommendation(req: RouteRequest, db: Session = Depends(get_db)):
    """
    Computes best traffic-aware route and up to 2 connected alternative routes.
    """
    try:
        # Backward compatibility if legacy Minneapolis INT_01..INT_06 explicitly passed
        if req.source_id and req.destination_id and not (req.origin or req.destination):
            if req.source_id.startswith("INT_") and req.destination_id.startswith("INT_"):
                res = _legacy_recommender.recommend_route(
                    source_id=req.source_id,
                    destination_id=req.destination_id,
                )
                db.add(RouteRecommendation(
                    source_id=req.source_id,
                    destination_id=req.destination_id,
                    shortest_dist_m=res["shortest_distance_route"]["total_distance_m"],
                    shortest_time_sec=res["shortest_distance_route"]["estimated_travel_time_sec"],
                    fastest_dist_m=res["congestion_aware_fastest_route"]["total_distance_m"],
                    fastest_time_sec=res["congestion_aware_fastest_route"]["estimated_travel_time_sec"],
                    time_saved_sec=res["recommendation_summary"]["time_saved_seconds"],
                ))
                db.commit()
                return res

        origin_q = req.origin or req.source_id
        dest_q = req.destination or req.destination_id
        res = recommend_smart_routes(
            origin=origin_q,
            destination=dest_q,
            origin_lat=req.origin_lat,
            origin_lon=req.origin_lon,
            dest_lat=req.dest_lat,
            dest_lon=req.dest_lon,
            city_id=req.city or DEFAULT_CITY,
            db=db,
        )

        # Log primary vs first alternative (if any) into route_recommendations table
        routes = res.get("routes", [])
        if routes:
            best = routes[0]
            alt = routes[1] if len(routes) > 1 else best
            db.add(RouteRecommendation(
                source_id=res["origin"].get("nearest_node_id") or res["origin"]["resolved_name"][:45],
                destination_id=res["destination"].get("nearest_node_id") or res["destination"]["resolved_name"][:45],
                shortest_dist_m=alt["distance_m"],
                shortest_time_sec=alt["estimated_travel_time_sec"],
                fastest_dist_m=best["distance_m"],
                fastest_time_sec=best["estimated_travel_time_sec"],
                time_saved_sec=max(0.0, round(alt["estimated_travel_time_sec"] - best["estimated_travel_time_sec"], 1)),
            ))
            db.commit()

        return res
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
