"""Direct Places API endpoints - bypass LLM for specific queries."""

import logging
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.deps import get_google_client
from app.services.google.logic import find_metro_options, find_nearest_airport
from app.services.google.maps_client import GoogleMapsClient

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/places/nearest-airport")
async def nearest_airport(
    lat: Annotated[float, Query(description="Latitude")],
    lng: Annotated[float, Query(description="Longitude")],
    google_client: Annotated[GoogleMapsClient, Depends(get_google_client)],
) -> dict[str, Any]:
    """
    Find nearest airport from given coordinates.

    Args:
        lat: Latitude
        lng: Longitude
        google_client: Google Maps API client

    Returns:
        Airport information with primary and alternatives

    Raises:
        HTTPException: On API errors
    """
    logger.info(f"Direct airport query: ({lat}, {lng})")

    try:
        result = await find_nearest_airport(google_client, lat, lng)
        return result
    except Exception as e:
        logger.exception(f"Airport query failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to find nearest airport: {str(e)}",
        )


@router.get("/places/metro-options")
async def metro_options(
    lat: Annotated[float, Query(description="Latitude")],
    lng: Annotated[float, Query(description="Longitude")],
    google_client: Annotated[GoogleMapsClient, Depends(get_google_client)],
) -> dict[str, Any]:
    """
    Find metro/transit options with distance vs travel time comparison.

    Args:
        lat: Latitude
        lng: Longitude
        google_client: Google Maps API client

    Returns:
        Metro options sorted by distance and best travel time

    Raises:
        HTTPException: On API errors
    """
    logger.info(f"Direct metro query: ({lat}, {lng})")

    try:
        result = await find_metro_options(google_client, lat, lng)
        return result
    except Exception as e:
        logger.exception(f"Metro query failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to find metro options: {str(e)}",
        )
