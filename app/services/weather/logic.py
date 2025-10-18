"""Business logic for weather queries."""

import logging
from typing import Any

from app.services.weather.weather_client import WeatherClient

logger = logging.getLogger(__name__)


async def get_current_weather(
    client: WeatherClient,
    lat: float,
    lng: float,
) -> dict[str, Any]:
    """
    Get current weather for given coordinates with formatted response.

    Args:
        client: OpenWeatherMap API client
        lat: Latitude
        lng: Longitude

    Returns:
        Formatted weather data dictionary
    """
    logger.info(f"Getting weather for ({lat}, {lng})")

    try:
        # Get weather data using Current Weather Data endpoint
        weather_data = await client.get_weather(
            lat=lat,
            lng=lng,
            units="metric",
        )

        # Map fields from 2.5/weather to our unified structure
        main = weather_data.get("main", {})
        wind = weather_data.get("wind", {})
        clouds = weather_data.get("clouds", {})
        visibility = weather_data.get("visibility")
        dt = weather_data.get("dt")

        # Extract and format relevant information
        result = {
            "location": {
                "lat": lat,
                "lng": lng,
            },
            "current": {
                "timestamp": dt,
                "temperature": main.get("temp"),
                "feels_like": main.get("feels_like"),
                "pressure": main.get("pressure"),
                "humidity": main.get("humidity"),
                "dew_point": None,
                "uvi": None,
                "clouds": clouds.get("all"),
                "visibility": visibility,
                "wind_speed": wind.get("speed"),
                "wind_deg": wind.get("deg"),
            },
            "description": None,
            "icon": None,
            "summary": None,
        }

        # Extract weather description
        weather_array = weather_data.get("weather", [])
        if weather_array:
            weather_info = weather_array[0]
            result["description"] = weather_info.get("description", "").capitalize()
            result["icon"] = weather_info.get("icon")
            main_weather = weather_info.get("main", "")

            # Generate human-readable summary
            temp = result["current"]["temperature"]
            feels = result["current"]["feels_like"]
            humidity = result["current"]["humidity"]
            wind = result["current"]["wind_speed"]

            summary_parts = [
                f"{result['description']}",
                f"Temperature: {temp}°C (feels like {feels}°C)",
                f"Humidity: {humidity}%",
            ]

            if wind:
                summary_parts.append(f"Wind: {wind} m/s")

            if result["current"]["visibility"]:
                visibility_km = result["current"]["visibility"] / 1000
                summary_parts.append(f"Visibility: {visibility_km:.1f} km")

            result["summary"] = ". ".join(summary_parts) + "."

        else:
            result["summary"] = (
                f"Current temperature: {result['current']['temperature']}°C, "
                f"humidity: {result['current']['humidity']}%."
            )

        return result

    except Exception as e:
        logger.exception(f"Weather query failed: {e}")
        raise
