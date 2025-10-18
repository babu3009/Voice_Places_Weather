"""Direct Weather API endpoint."""

import logging
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.config import Settings, get_settings
from app.deps import get_weather_client
from app.services.weather.logic import get_current_weather
from app.services.weather.weather_client import WeatherClient

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/weather/current")
async def current_weather(
    lat: Annotated[float | None, Query(description="Latitude")] = None,
    lng: Annotated[float | None, Query(description="Longitude")] = None,
    location: Annotated[str | None, Query(description="Location name (city, address)")] = None,
    settings: Annotated[Settings, Depends(get_settings)] = None,
    weather_client: Annotated[WeatherClient | None, Depends(get_weather_client)] = None,
) -> dict[str, Any]:
    """
    Get current weather for coordinates or location name.

    Args:
        lat: Latitude (required if location not provided)
        lng: Longitude (required if location not provided)
        location: Location name to geocode (alternative to lat/lng)
        settings: Application settings
        weather_client: Weather API client

    Returns:
        Current weather information

    Raises:
        HTTPException: On API errors or missing configuration
    """
    if not weather_client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Weather service is not configured. Add OPENWEATHER_API_KEY to .env",
        )

    # Determine coordinates
    weather_lat = lat
    weather_lng = lng
    location_name = None

    if location:
        # Geocode the location name using OpenWeather geocoding
        try:
            geo = await weather_client.geocode_location(location)
            if geo is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Could not find location: {location}",
                )
            weather_lat = geo["lat"]
            weather_lng = geo["lng"]
            location_name = geo.get("name", location)
        except Exception as e:
            logger.exception(f"Geocoding error: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Geocoding service error: {str(e)}",
            )

    # Use defaults if still not set
    if weather_lat is None or weather_lng is None:
        weather_lat = settings.DEFAULT_LAT
        weather_lng = settings.DEFAULT_LNG
        location_name = "Default location"

    logger.info(f"Direct weather query for ({weather_lat}, {weather_lng})")

    try:
        result = await get_current_weather(weather_client, weather_lat, weather_lng)
        if location_name:
            result["location"]["name"] = location_name
        else:
            # Enrich with reverse geocoded name if available
            try:
                rev = await weather_client.reverse_geocode(weather_lat, weather_lng)
                if rev and rev.get("name"):
                    result["location"]["name"] = rev["name"]
            except Exception:
                pass
        return result
    except Exception as e:
        logger.exception(f"Weather query failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get weather: {str(e)}",
        )
