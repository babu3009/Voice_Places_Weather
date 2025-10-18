import pytest
import respx
import httpx

from app.services.places.places_service import PlacesService


@respx.mock
@pytest.mark.asyncio
async def test_search_place_text_v1_and_details_mapping():
    svc = PlacesService(api_key="TEST")

    # Text search returns one place id
    respx.post("https://places.googleapis.com/v1/places:searchText").mock(
        return_value=httpx.Response(200, json={
            "places": [{
                "id": "places/XYZ",
                "displayName": {"text": "Taj Mahal"},
                "location": {"latitude": 27.1751, "longitude": 78.0421},
                "formattedAddress": "Agra, India",
            }]
        })
    )

    # Details for that place id
    respx.get("https://places.googleapis.com/v1/places/places%2FXYZ").mock(
        return_value=httpx.Response(200, json={
            "id": "places/XYZ",
            "displayName": {"text": "Taj Mahal"},
            "formattedAddress": "Agra, India",
            "location": {"latitude": 27.1751, "longitude": 78.0421},
            "types": ["tourist_attraction","point_of_interest"],
            "rating": 4.8,
            "userRatingCount": 12345,
            "websiteUri": "https://www.tajmahal.gov.in/",
            "photos": [
                {"name": "places/XYZ/photos/ABC"}
            ],
            "regularOpeningHours": {"weekdayDescriptions": ["Mon-Fri: 9-5"]},
            "currentOpeningHours": {"openNow": True}
        })
    )

    result = await svc.search_place("Taj Mahal")
    assert result["name"] == "Taj Mahal"
    assert result["place_type"] == "landmark"
    assert result["photo_urls"] and result["photo_urls"][0].startswith("https://places.googleapis.com/v1/")

    await svc.__aexit__(None, None, None)


@respx.mock
@pytest.mark.asyncio
async def test_search_hotels_nearby_v1_maps():
    svc = PlacesService(api_key="TEST")

    respx.post("https://places.googleapis.com/v1/places:searchNearby").mock(
        return_value=httpx.Response(200, json={
            "places": [
                {"id": "places/HOTEL1", "displayName": {"text": "Hotel One"}},
                {"id": "places/HOTEL2", "displayName": {"text": "Hotel Two"}},
            ]
        })
    )

    respx.get("https://places.googleapis.com/v1/places/places%2FHOTEL1").mock(
        return_value=httpx.Response(200, json={
            "id": "places/HOTEL1",
            "displayName": {"text": "Hotel One"},
            "formattedAddress": "Addr1",
            "location": {"latitude": 1.0, "longitude": 2.0},
            "types": ["lodging"],
        })
    )
    respx.get("https://places.googleapis.com/v1/places/places%2FHOTEL2").mock(
        return_value=httpx.Response(200, json={
            "id": "places/HOTEL2",
            "displayName": {"text": "Hotel Two"},
            "formattedAddress": "Addr2",
            "location": {"latitude": 3.0, "longitude": 4.0},
            "types": ["lodging"],
        })
    )

    hotels = await svc.search_hotels_nearby(12.0, 77.0)
    assert len(hotels) == 2
    assert {h["name"] for h in hotels} == {"Hotel One", "Hotel Two"}

    await svc.__aexit__(None, None, None)
