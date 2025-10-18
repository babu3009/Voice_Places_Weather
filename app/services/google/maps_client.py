"""Google Maps Platform API client wrapper."""

import logging
import math
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class GoogleMapsClient:
    """Async HTTP client for Google Maps Platform APIs."""

    # Legacy base (kept for reference)
    PLACES_BASE_URL = "https://maps.googleapis.com/maps/api/place"
    # Places API (New) v1 base
    PLACES_V1_BASE_URL = "https://places.googleapis.com/v1"
    DISTANCE_MATRIX_URL = "https://maps.googleapis.com/maps/api/distancematrix/json"

    def __init__(self, api_key: str):
        """
        Initialize Google Maps client.

        Args:
            api_key: Google Maps API key
        """
        self.api_key = api_key
        self.client = httpx.AsyncClient(timeout=30.0)
        logger.info("Initialized Google Maps client")

    async def nearby_search(
        self,
        lat: float,
        lng: float,
        keyword: str | None = None,
        place_type: str | None = None,
        radius: int = 50000,  # 50km
        rankby: str = "distance",
    ) -> dict[str, Any]:
        """
        Search for nearby places using Places API (New) v1 Nearby Search.

        Args:
            lat: Latitude
            lng: Longitude
            keyword: Search keyword (e.g., "airport")
            place_type: Place type (e.g., "airport", "subway_station")
            radius: Search radius in meters (max 50000)
            rankby: Ranking method ("distance" or "prominence")

        Returns:
            API response dict

        Raises:
            Exception: On API errors
        """
        url = f"{self.PLACES_V1_BASE_URL}/places:searchNearby"

        # Build v1 request body
        body: dict[str, Any] = {
            "locationRestriction": {
                "circle": {
                    "center": {"latitude": lat, "longitude": lng},
                    "radius": float(radius),
                }
            },
            "maxResultCount": 20,
        }

        # Rank preference mapping
        body["rankPreference"] = "DISTANCE" if rankby == "distance" else "RELEVANCE"

        # Prefer type filtering via includedTypes when provided
        if place_type:
            body["includedTypes"] = [place_type]

        # If only a keyword is provided without a type, fallback to text search semantics by
        # biasing results with a type most likely matching the keyword when obvious (e.g., airport)
        # Otherwise, Places API (New) expects searchText for free text; keeping nearby here for simplicity.
        if keyword and not place_type:
            # Basic heuristic for common keywords
            keyword_map = {
                "airport": "airport",
                "metro": "subway_station",
                "subway": "subway_station",
                "train": "train_station",
            }
            mapped_type = keyword_map.get(keyword.lower())
            if mapped_type:
                body["includedTypes"] = [mapped_type]

        try:
            headers = {
                "X-Goog-Api-Key": self.api_key,
                # Limit fields for smaller/faster responses
                "X-Goog-FieldMask": (
                    "places.id,places.displayName,places.location,places.types,"
                    "places.formattedAddress,places.rating,places.userRatingCount"
                ),
            }
            response = await self.client.post(url, json=body, headers=headers)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as se:
                # Extract detailed error if available
                err_detail = None
                try:
                    j = response.json()
                    if isinstance(j, dict) and isinstance(j.get("error"), dict):
                        err = j["error"]
                        err_detail = f"{err.get('status')}: {err.get('message')}"
                except Exception:
                    pass

                # Fallback: try text search if 403 (often due to unenabled Nearby Search or key restriction)
                if response.status_code == 403:
                    logger.warning(
                        f"Nearby search forbidden (403). {err_detail or ''} Falling back to places:searchText."
                    )
                    # Build a text query from inputs
                    query = keyword
                    if not query and place_type:
                        type_to_query = {
                            "subway_station": "subway station",
                            "train_station": "train station",
                            "airport": "airport",
                            "transit_station": "transit station",
                        }
                        query = type_to_query.get(place_type, place_type.replace("_", " "))

                    if not query:
                        raise Exception(
                            f"Google Places API error (403). {err_detail or ''} and no fallback query available."
                        )

                    # Execute text search with location bias
                    mapped = await self._search_text_v1(lat, lng, query, radius)
                    # Sort by distance if requested
                    if rankby == "distance":
                        def haversine(lat1, lon1, lat2, lon2):
                            R = 6371000
                            phi1 = math.radians(lat1)
                            phi2 = math.radians(lat2)
                            dphi = math.radians(lat2 - lat1)
                            dlambda = math.radians(lon2 - lon1)
                            a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
                            return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1-a))

                        mapped.sort(
                            key=lambda r: haversine(
                                lat,
                                lng,
                                r.get("geometry", {}).get("location", {}).get("lat") or 0.0,
                                r.get("geometry", {}).get("location", {}).get("lng") or 0.0,
                            )
                        )
                    return {"results": mapped}

                # Otherwise, raise with more details
                msg = f"Google Places HTTP error: {se}"
                if err_detail:
                    msg += f" | {err_detail}"
                logger.error(msg)
                raise

            data = response.json()

            # v1 responses contain a 'places' array
            places = data.get("places", []) or []

            # Map to legacy-like structure expected by callers
            mapped_results: list[dict[str, Any]] = []
            for p in places:
                loc = p.get("location", {})
                display = (p.get("displayName") or {}).get("text") or p.get("id")
                mapped_results.append(
                    {
                        "name": display,
                        "place_id": p.get("id"),
                        "geometry": {
                            "location": {
                                "lat": loc.get("latitude"),
                                "lng": loc.get("longitude"),
                            }
                        },
                        "vicinity": p.get("formattedAddress"),
                        "types": p.get("types", []),
                        "rating": p.get("rating"),
                        "user_ratings_total": p.get("userRatingCount", 0),
                    }
                )

            logger.debug(f"Nearby search returned {len(mapped_results)} results")
            return {"results": mapped_results}

        except httpx.HTTPError as e:
            logger.exception(f"Google Places HTTP error: {e}")
            raise Exception(f"Failed to search places: {e}")

    async def place_details(self, place_id: str) -> dict[str, Any]:
        """
        Get detailed information about a place.

        Args:
            place_id: Google Place ID

        Returns:
            Place details dict

        Raises:
            Exception: On API errors
        """
        # Places API (New) uses resource name 'places/{id}'
        url = f"{self.PLACES_V1_BASE_URL}/places/{place_id}"

        try:
            headers = {
                "X-Goog-Api-Key": self.api_key,
                "X-Goog-FieldMask": (
                    "id,displayName,location,types,rating,userRatingCount,formattedAddress"
                ),
            }
            response = await self.client.get(url, headers=headers)
            response.raise_for_status()
            p = response.json()

            loc = p.get("location", {})
            display = (p.get("displayName") or {}).get("text") or p.get("id")
            mapped = {
                "name": display,
                "place_id": p.get("id"),
                "geometry": {
                    "location": {
                        "lat": loc.get("latitude"),
                        "lng": loc.get("longitude"),
                    }
                },
                "types": p.get("types", []),
                "rating": p.get("rating"),
                "user_ratings_total": p.get("userRatingCount", 0),
                "formatted_address": p.get("formattedAddress"),
            }
            return mapped

        except httpx.HTTPError as e:
            logger.exception(f"Google Place Details HTTP error: {e}")
            raise Exception(f"Failed to get place details: {e}")

    async def _search_text_v1(
        self,
        lat: float,
        lng: float,
        query: str,
        radius: int,
    ) -> list[dict[str, Any]]:
        """Fallback to Places API (New) Text Search and map to legacy-like results list."""
        url = f"{self.PLACES_V1_BASE_URL}/places:searchText"
        body: dict[str, Any] = {
            "textQuery": query,
            "maxResultCount": 20,
            "locationBias": {
                "circle": {
                    "center": {"latitude": lat, "longitude": lng},
                    "radius": float(radius),
                }
            },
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
        mapped: list[dict[str, Any]] = []
        for p in places:
            loc = p.get("location", {})
            display = (p.get("displayName") or {}).get("text") or p.get("id")
            mapped.append(
                {
                    "name": display,
                    "place_id": p.get("id"),
                    "geometry": {
                        "location": {
                            "lat": loc.get("latitude"),
                            "lng": loc.get("longitude"),
                        }
                    },
                    "vicinity": p.get("formattedAddress"),
                    "types": p.get("types", []),
                    "rating": p.get("rating"),
                    "user_ratings_total": p.get("userRatingCount", 0),
                }
            )
        return mapped

    async def distance_matrix(
        self,
        origins: list[tuple[float, float]],
        destinations: list[tuple[float, float]],
        mode: str = "driving",
        departure_time: str = "now",
        traffic_model: str = "best_guess",
    ) -> dict[str, Any]:
        """
        Calculate travel distance and time with live traffic.

        Args:
            origins: List of (lat, lng) tuples
            destinations: List of (lat, lng) tuples
            mode: Travel mode ("driving", "walking", "bicycling", "transit")
            departure_time: "now" or Unix timestamp
            traffic_model: "best_guess", "pessimistic", or "optimistic"

        Returns:
            Distance Matrix API response

        Raises:
            Exception: On API errors
        """
        origins_str = "|".join(f"{lat},{lng}" for lat, lng in origins)
        destinations_str = "|".join(f"{lat},{lng}" for lat, lng in destinations)

        params: dict[str, Any] = {
            "origins": origins_str,
            "destinations": destinations_str,
            "mode": mode,
            "key": self.api_key,
        }

        if mode == "driving" and departure_time:
            params["departure_time"] = departure_time
            params["traffic_model"] = traffic_model

        try:
            response = await self.client.get(self.DISTANCE_MATRIX_URL, params=params)
            response.raise_for_status()
            data = response.json()

            if data.get("status") not in ["OK"]:
                error = data.get("error_message", data.get("status"))
                raise Exception(f"Google Distance Matrix API error: {error}")

            logger.debug(
                f"Distance matrix computed for {len(origins)} origins, {len(destinations)} destinations"
            )
            return data

        except httpx.HTTPError as e:
            logger.exception(f"Google Distance Matrix HTTP error: {e}")
            raise Exception(f"Failed to calculate distances: {e}")

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.client.aclose()
