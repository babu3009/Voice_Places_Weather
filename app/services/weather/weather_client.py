"""OpenWeatherMap API client wrapper."""

import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class WeatherClient:
    """Async HTTP client for OpenWeatherMap API."""
    # Current weather endpoint
    CURRENT_URL = "https://api.openweathermap.org/data/2.5/weather"
    GEO_DIRECT_URL = "https://api.openweathermap.org/geo/1.0/direct"
    GEO_REVERSE_URL = "https://api.openweathermap.org/geo/1.0/reverse"

    def __init__(self, api_key: str):
        """
        Initialize OpenWeatherMap client.

        Args:
            api_key: OpenWeatherMap API key
        """
        self.api_key = api_key
        self.client = httpx.AsyncClient(timeout=30.0)
        logger.info("Initialized OpenWeatherMap client")

    async def get_weather(
        self,
        lat: float,
        lng: float,
        units: str = "metric",
    ) -> dict[str, Any]:
        """Get current weather for coordinates using Current Weather Data (2.5/weather).

        Args:
            lat: Latitude
            lng: Longitude
            units: Units of measurement (metric, imperial, standard)

        Returns:
            Weather data dictionary

        Raises:
            Exception: On API errors
        """
        params = {
            "lat": lat,
            "lon": lng,
            "appid": self.api_key,
            "units": units,
        }

        try:
            response = await self.client.get(self.CURRENT_URL, params=params)
            response.raise_for_status()
            data = response.json()

            logger.debug(f"Weather data retrieved for ({lat}, {lng})")
            return data

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                raise Exception(
                    "OpenWeatherMap API authentication failed. Check your API key."
                )
            elif e.response.status_code == 404:
                raise Exception("Location not found by OpenWeatherMap API.")
            else:
                logger.exception(f"OpenWeatherMap HTTP error: {e}")
                raise Exception(f"Weather API request failed: {e}")
        except httpx.HTTPError as e:
            logger.exception(f"OpenWeatherMap connection error: {e}")
            raise Exception(f"Failed to connect to weather service: {e}")

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.client.aclose()

    async def geocode_location(self, query: str, limit: int = 1) -> dict[str, Any] | None:
        """Resolve a location name to coordinates using OpenWeather's Geocoding API.

        Args:
            query: Free-form location name (city, address, landmark)
            limit: Max results to return (default 1)

        Returns:
            A dict with keys: {"lat": float, "lng": float, "name": str} or None if not found.

        Raises:
            Exception: On API errors
        """
        params = {
            "q": query,
            "limit": limit,
            "appid": self.api_key,
        }

        try:
            response = await self.client.get(self.GEO_DIRECT_URL, params=params)
            response.raise_for_status()
            data = response.json()

            if not isinstance(data, list) or len(data) == 0:
                return None

            top = data[0]
            lat = top.get("lat")
            lon = top.get("lon")
            name_parts = [p for p in [top.get("name"), top.get("state"), top.get("country")] if p]
            display_name = ", ".join(name_parts) if name_parts else query

            if lat is None or lon is None:
                return None

            return {"lat": float(lat), "lng": float(lon), "name": display_name}

        except httpx.HTTPError as e:
            logger.exception(f"OpenWeather geocoding error: {e}")
            raise Exception(f"Failed to geocode location: {e}")

    async def reverse_geocode(self, lat: float, lng: float, limit: int = 1) -> dict[str, Any] | None:
        """Resolve coordinates to a display name using OpenWeather's Reverse Geocoding API.

        Args:
            lat: Latitude
            lng: Longitude
            limit: Max results to return (default 1)

        Returns:
            A dict with keys: {"name": str, "lat": float, "lng": float} or None if not found.
        """
        params = {
            "lat": lat,
            "lon": lng,
            "limit": limit,
            "appid": self.api_key,
        }

        try:
            response = await self.client.get(self.GEO_REVERSE_URL, params=params)
            response.raise_for_status()
            data = response.json()

            if not isinstance(data, list) or len(data) == 0:
                return None

            top = data[0]
            name_parts = [p for p in [top.get("name"), top.get("state"), top.get("country")] if p]
            display_name = ", ".join(name_parts) if name_parts else None

            return {
                "name": display_name or None,
                "lat": float(top.get("lat", lat)),
                "lng": float(top.get("lon", lng)),
            }

        except httpx.HTTPError as e:
            logger.exception(f"OpenWeather reverse geocoding error: {e}")
            return None
