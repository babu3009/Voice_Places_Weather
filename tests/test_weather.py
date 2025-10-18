import pytest
import respx
import httpx

from app.services.weather.weather_client import WeatherClient
from app.services.weather.logic import get_current_weather


@respx.mock
@pytest.mark.asyncio
async def test_weather_client_and_formatting():
    client = WeatherClient(api_key="TEST")

    respx.get("https://api.openweathermap.org/data/2.5/weather").mock(
        return_value=httpx.Response(200, json={
            "coord": {"lon": 56.78, "lat": 12.34},
            "weather": [
                {"id": 800, "main": "Clear", "description": "clear sky", "icon": "01d"}
            ],
            "base": "stations",
            "main": {
                "temp": 28.5,
                "feels_like": 30.1,
                "pressure": 1005,
                "humidity": 60,
                "temp_min": 27.0,
                "temp_max": 30.0
            },
            "visibility": 8000,
            "wind": {"speed": 3.6, "deg": 270},
            "clouds": {"all": 20},
            "dt": 1234567890,
            "sys": {"country": "IN"},
            "name": "TestCity"
        })
    )

    data = await get_current_weather(client, 12.34, 56.78)
    assert data["location"]["lat"] == 12.34
    assert data["current"]["temperature"] == 28.5
    assert data["description"] == "Clear sky"
    assert "Temperature:" in data["summary"]

    await client.__aexit__(None, None, None)


@respx.mock
@pytest.mark.asyncio
async def test_geocode_location_owm_direct():
    client = WeatherClient(api_key="TEST")

    respx.get("https://api.openweathermap.org/geo/1.0/direct").mock(
        return_value=httpx.Response(200, json=[{
            "name": "Tokyo",
            "lat": 35.6895,
            "lon": 139.6917,
            "country": "JP",
            "state": "Tokyo"
        }])
    )

    result = await client.geocode_location("Tokyo")
    assert result is not None
    assert result["lat"] == 35.6895
    assert result["lng"] == 139.6917
    assert "Tokyo" in result["name"]

    await client.__aexit__(None, None, None)
