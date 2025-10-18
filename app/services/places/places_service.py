"""Service for fetching landmark and hotel information."""

import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class PlacesService:
    """Service for fetching detailed place information using Google Places API (New) v1."""

    def __init__(self, api_key: str):
        """
        Initialize Places Service.

        Args:
            api_key: Google Maps API key
        """
        self.api_key = api_key
        self.client = httpx.AsyncClient(timeout=30.0)
        logger.info("Initialized PlacesService")

    async def search_place(
        self,
        query: str,
        location: tuple[float, float] | None = None,
    ) -> dict[str, Any] | None:
        """
        Search for a place by name using Places API (New) v1 Text Search.

        Args:
            query: Place name or search query
            location: Optional (lat, lng) tuple to bias results

        Returns:
            Place details dictionary or None if not found
        """
        try:
            url = "https://places.googleapis.com/v1/places:searchText"
            body: dict[str, Any] = {
                "textQuery": query,
                "maxResultCount": 10,
            }
            if location:
                body["locationBias"] = {
                    "circle": {
                        "center": {"latitude": location[0], "longitude": location[1]},
                        "radius": 50000.0,
                    }
                }

            headers = {
                "X-Goog-Api-Key": self.api_key,
                "X-Goog-FieldMask": (
                    "places.id,places.displayName,places.location,places.types,"
                    "places.formattedAddress,places.rating,places.userRatingCount"
                ),
            }

            response = await self.client.post(url, json=body, headers=headers)
            response.raise_for_status()
            data = response.json()

            places = data.get("places", []) or []
            if places:
                first = places[0]
                place_id = first.get("id")
                if place_id:
                    return await self.get_place_details(place_id)

                # Fallback to basic format
                return self._format_basic_place_v1(first)

            logger.warning(f"No results found for query: {query}")
            return None

        except Exception as e:
            logger.exception(f"Place search failed: {e}")
            return None

    async def get_place_details(self, place_id: str) -> dict[str, Any]:
        """
        Get detailed information about a place.

        Args:
            place_id: Google Place ID

        Returns:
            Detailed place information
        """
        try:
            url = f"https://places.googleapis.com/v1/places/{place_id}"
            headers = {
                "X-Goog-Api-Key": self.api_key,
                "X-Goog-FieldMask": (
                    "id,displayName,formattedAddress,location,types,rating,userRatingCount,"
                    "nationalPhoneNumber,internationalPhoneNumber,websiteUri,"
                    "regularOpeningHours.weekdayDescriptions,currentOpeningHours.openNow,"
                    "priceLevel,editorialSummary.text,photos"
                ),
            }

            response = await self.client.get(url, headers=headers)
            response.raise_for_status()
            place = response.json()
            return self._format_place_details_v1(place)

        except Exception as e:
            logger.exception(f"Failed to get place details: {e}")
            return {}

    async def search_hotels_nearby(
        self,
        lat: float,
        lng: float,
        radius: int = 5000,
        keyword: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search for hotels near a location.

        Args:
            lat: Latitude
            lng: Longitude
            radius: Search radius in meters (default 5km)
            keyword: Optional keyword to filter hotels

        Returns:
            List of hotel information
        """
        try:
            url = "https://places.googleapis.com/v1/places:searchNearby"
            body: dict[str, Any] = {
                "locationRestriction": {
                    "circle": {
                        "center": {"latitude": lat, "longitude": lng},
                        "radius": float(radius),
                    }
                },
                "includedTypes": ["lodging"],
                "maxResultCount": 10,
                "rankPreference": "RELEVANCE",
            }
            if keyword:
                # For v1, free text should use searchText; here we keep nearby and rely on keyword via filtering
                body["textQuery"] = keyword

            headers = {
                "X-Goog-Api-Key": self.api_key,
                "X-Goog-FieldMask": (
                    "places.id,places.displayName,places.location,places.types,"
                    "places.formattedAddress,places.rating,places.userRatingCount"
                ),
            }

            response = await self.client.post(url, json=body, headers=headers)
            response.raise_for_status()
            data = response.json()

            places = data.get("places", []) or []
            hotels: list[dict[str, Any]] = []
            for p in places[:5]:
                pid = p.get("id")
                if pid:
                    details = await self.get_place_details(pid)
                    if details:
                        hotels.append(details)
                else:
                    hotels.append(self._format_basic_place_v1(p))

            return hotels

        except Exception as e:
            logger.exception(f"Hotel search failed: {e}")
            return []

    def _format_basic_place_v1(self, p: dict) -> dict[str, Any]:
        """Format basic place data from v1 search results."""
        loc = p.get("location", {})
        display = (p.get("displayName") or {}).get("text") or p.get("id")

        return {
            "name": display,
            "address": p.get("formattedAddress", "Address not available"),
            "location": {
                "lat": loc.get("latitude"),
                "lng": loc.get("longitude"),
            },
            "rating": p.get("rating"),
            "total_ratings": p.get("userRatingCount", 0),
            "types": p.get("types", []),
            "place_id": p.get("id"),
        }

    def _format_place_details_v1(self, p: dict) -> dict[str, Any]:
        """Format detailed place information from v1 get Place."""
        loc = (p.get("location") or {})
        types = p.get("types", [])

        # Reviews
        reviews = p.get("reviews", [])
        formatted_reviews: list[dict[str, Any]] = []
        for review in reviews[:3]:
            author = None
            if isinstance(review.get("authorAttribution"), dict):
                author = review["authorAttribution"].get("displayName")
            formatted_reviews.append(
                {
                    "author": author,
                    "rating": review.get("rating"),
                    "text": (review.get("text") or "")[:200] + "...",
                    "time": review.get("publishTime"),
                }
            )

        # Place type
        landmark_types = {
            "tourist_attraction",
            "point_of_interest",
            "museum",
            "monument",
            "place_of_worship",
            "park",
        }
        is_landmark = any(t in landmark_types for t in types)
        is_hotel = "lodging" in types

        # Photos
        photo_urls: list[str] = []
        for photo in (p.get("photos") or [])[:3]:
            name = photo.get("name")  # e.g., places/PLACE_ID/photos/PHOTO_ID
            if name:
                photo_urls.append(
                    f"https://places.googleapis.com/v1/{name}/media?maxWidthPx=400&key={self.api_key}"
                )

        # Opening hours
        opening_hours: dict[str, Any] | None = None
        if p.get("currentOpeningHours") or p.get("regularOpeningHours"):
            opening_hours = {
                "open_now": (p.get("currentOpeningHours") or {}).get("openNow"),
                "weekday_text": (p.get("regularOpeningHours") or {}).get(
                    "weekdayDescriptions", []
                ),
            }

        formatted = {
            "name": (p.get("displayName") or {}).get("text") or p.get("id"),
            "address": p.get("formattedAddress"),
            "location": {
                "lat": (loc or {}).get("latitude"),
                "lng": (loc or {}).get("longitude"),
            },
            "rating": p.get("rating"),
            "total_ratings": p.get("userRatingCount", 0),
            "types": types,
            "place_type": "landmark" if is_landmark else "hotel" if is_hotel else "place",
            "phone": p.get("nationalPhoneNumber") or p.get("internationalPhoneNumber"),
            "website": p.get("websiteUri"),
            "reviews": formatted_reviews,
            "photo_urls": photo_urls,
            "place_id": p.get("id"),
            "business_status": p.get("businessStatus"),
        }

        if opening_hours is not None:
            formatted["opening_hours"] = opening_hours

        # Price level (enum to int-like scale if possible)
        if p.get("priceLevel") is not None:
            formatted["price_level"] = p.get("priceLevel")

        # Editorial summary
        if p.get("editorialSummary"):
            formatted["summary"] = (p["editorialSummary"] or {}).get("text")

        # Google Maps link
        if formatted["location"]["lat"] and formatted["location"]["lng"]:
            formatted["google_maps_url"] = (
                f"https://www.google.com/maps/search/?api=1&query={formatted['location']['lat']},{formatted['location']['lng']}"
            )

        return formatted

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.client.aclose()
