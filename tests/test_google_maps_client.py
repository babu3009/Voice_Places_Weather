import pytest
import respx
import httpx

from app.services.google.maps_client import GoogleMapsClient


@respx.mock
@pytest.mark.asyncio
async def test_nearby_search_v1_maps_to_legacy_shape():
    client = GoogleMapsClient(api_key="TEST")

    route = respx.post("https://places.googleapis.com/v1/places:searchNearby").mock(
        return_value=httpx.Response(200, json={
            "places": [
                {
                    "id": "places/ChIJ123",
                    "displayName": {"text": "Test Station"},
                    "location": {"latitude": 12.34, "longitude": 56.78},
                    "formattedAddress": "Addr",
                    "types": ["subway_station"],
                    "rating": 4.2,
                    "userRatingCount": 10,
                }
            ]
        })
    )

    data = await client.nearby_search(12.0, 77.0, place_type="subway_station", rankby="distance")
    assert "results" in data
    assert len(data["results"]) == 1
    r = data["results"][0]
    assert r["name"] == "Test Station"
    assert r["place_id"].startswith("places/")
    assert r["geometry"]["location"]["lat"] == 12.34
    assert r["geometry"]["location"]["lng"] == 56.78

    await client.__aexit__(None, None, None)


@respx.mock
@pytest.mark.asyncio
async def test_place_details_v1_maps_basic_fields():
    client = GoogleMapsClient(api_key="TEST")

    respx.get("https://places.googleapis.com/v1/places/places%2FChIJ123").mock(
        return_value=httpx.Response(200, json={
            "id": "places/ChIJ123",
            "displayName": {"text": "Test Place"},
            "location": {"latitude": 1.23, "longitude": 4.56},
            "types": ["point_of_interest"],
            "rating": 4.0,
            "userRatingCount": 5,
            "formattedAddress": "Somewhere"
        })
    )

    details = await client.place_details("places/ChIJ123")
    assert details["name"] == "Test Place"
    assert details["geometry"]["location"]["lat"] == 1.23
    assert details["formatted_address"] == "Somewhere"

    await client.__aexit__(None, None, None)


@respx.mock
@pytest.mark.asyncio
async def test_nearby_search_fallbacks_to_text_on_403():
    client = GoogleMapsClient(api_key="TEST")

    # Nearby search returns 403 Forbidden
    respx.post("https://places.googleapis.com/v1/places:searchNearby").mock(
        return_value=httpx.Response(403, json={
            "error": {
                "code": 403,
                "message": "This API project is not authorized to use this API.",
                "status": "PERMISSION_DENIED"
            }
        })
    )

    # Text search succeeds and returns places
    respx.post("https://places.googleapis.com/v1/places:searchText").mock(
        return_value=httpx.Response(200, json={
            "places": [
                {
                    "id": "places/Metro123",
                    "displayName": {"text": "Fallback Metro"},
                    "location": {"latitude": 12.345, "longitude": 77.654},
                    "formattedAddress": "Metro Addr",
                    "types": ["subway_station"],
                    "rating": 4.5,
                    "userRatingCount": 42
                }
            ]
        })
    )

    data = await client.nearby_search(12.0, 77.0, place_type="subway_station", rankby="distance")
    assert "results" in data
    assert len(data["results"]) == 1
    assert data["results"][0]["name"] == "Fallback Metro"

    await client.__aexit__(None, None, None)
