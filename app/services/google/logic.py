"""Business logic for location queries using Google Maps APIs."""

import logging
import math
from typing import Any

from app.services.google.maps_client import GoogleMapsClient

logger = logging.getLogger(__name__)


def haversine_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """
    Calculate great-circle distance between two points in meters.

    Args:
        lat1: First point latitude
        lng1: First point longitude
        lat2: Second point latitude
        lng2: Second point longitude

    Returns:
        Distance in meters
    """
    R = 6371000  # Earth radius in meters

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lng2 - lng1)

    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


async def find_nearest_airport(
    client: GoogleMapsClient,
    lat: float,
    lng: float,
) -> dict[str, Any]:
    """
    Find nearest airport(s) from given coordinates.

    Args:
        client: Google Maps API client
        lat: User latitude
        lng: User longitude

    Returns:
        Dict with primary airport and alternatives
    """
    logger.info(f"Finding nearest airport for ({lat}, {lng})")

    # Search for nearby airports
    search_result = await client.nearby_search(
        lat=lat,
        lng=lng,
        keyword="airport",
        rankby="distance",
    )

    results = search_result.get("results", [])

    if not results:
        return {
            "primary": None,
            "alternatives": [],
            "reasoning": "No airports found within search radius",
        }

    # Get top N airports (up to 5)
    candidates = results[:5]

    # Calculate distances and get details
    airports = []
    for place in candidates:
        place_lat = place["geometry"]["location"]["lat"]
        place_lng = place["geometry"]["location"]["lng"]

        distance_m = haversine_distance(lat, lng, place_lat, place_lng)

        airports.append(
            {
                "name": place["name"],
                "place_id": place["place_id"],
                "lat": place_lat,
                "lng": place_lng,
                "distance_m": int(distance_m),
                "vicinity": place.get("vicinity", ""),
            }
        )

    # Calculate drive times using Distance Matrix
    if airports:
        origins = [(lat, lng)]
        destinations = [(a["lat"], a["lng"]) for a in airports]

        try:
            matrix = await client.distance_matrix(
                origins=origins,
                destinations=destinations,
                mode="driving",
                departure_time="now",
                traffic_model="best_guess",
            )

            # Extract travel times
            rows = matrix.get("rows", [])
            if rows and "elements" in rows[0]:
                for i, element in enumerate(rows[0]["elements"]):
                    if element["status"] == "OK" and i < len(airports):
                        airports[i]["drive_time_sec"] = element["duration"]["value"]
                        airports[i]["drive_time_text"] = element["duration"]["text"]
                    else:
                        airports[i]["drive_time_sec"] = None
                        airports[i]["drive_time_text"] = "N/A"

        except Exception as e:
            logger.warning(f"Failed to get drive times: {e}")
            for airport in airports:
                airport["drive_time_sec"] = None
                airport["drive_time_text"] = "N/A"

    # Add Google Maps URLs
    for airport in airports:
        airport["maps_url"] = (
            f"https://www.google.com/maps/dir/?api=1&destination={airport['lat']},{airport['lng']}"
        )

    # Sort by distance (already sorted from API, but ensure)
    airports.sort(key=lambda x: x["distance_m"])

    primary = airports[0] if airports else None
    alternatives = airports[1:] if len(airports) > 1 else []

    reasoning = f"Found {len(airports)} airport(s) within 50km. "
    if primary:
        reasoning += f"{primary['name']} is nearest by distance ({primary['distance_m'] / 1000:.1f} km)"
        if primary.get("drive_time_text"):
            reasoning += f" with ~{primary['drive_time_text']} drive time."

    return {
        "primary": primary,
        "alternatives": alternatives,
        "reasoning": reasoning,
    }


async def find_metro_options(
    client: GoogleMapsClient,
    lat: float,
    lng: float,
) -> dict[str, Any]:
    """
    Find metro/transit options with distance vs travel time comparison.

    Args:
        client: Google Maps API client
        lat: User latitude
        lng: User longitude

    Returns:
        Dict with stations by distance and best time option
    """
    logger.info(f"Finding metro options for ({lat}, {lng})")

    # Search for nearby metro/subway stations
    search_result = await client.nearby_search(
        lat=lat,
        lng=lng,
        place_type="subway_station",
        rankby="distance",
    )

    results = search_result.get("results", [])

    if not results:
        # Try broader transit_station search
        search_result = await client.nearby_search(
            lat=lat,
            lng=lng,
            place_type="transit_station",
            rankby="distance",
        )
        results = search_result.get("results", [])

    if not results:
        return {
            "by_distance": [],
            "best_time_option": None,
            "reasoning": "No metro or transit stations found nearby",
        }

    # Get top N stations (up to 8)
    candidates = results[:8]

    # Calculate distances
    stations = []
    for place in candidates:
        place_lat = place["geometry"]["location"]["lat"]
        place_lng = place["geometry"]["location"]["lng"]

        distance_m = haversine_distance(lat, lng, place_lat, place_lng)

        stations.append(
            {
                "name": place["name"],
                "place_id": place["place_id"],
                "lat": place_lat,
                "lng": place_lng,
                "distance_m": int(distance_m),
                "vicinity": place.get("vicinity", ""),
            }
        )

    # Calculate drive times using Distance Matrix
    if stations:
        origins = [(lat, lng)]
        destinations = [(s["lat"], s["lng"]) for s in stations]

        try:
            matrix = await client.distance_matrix(
                origins=origins,
                destinations=destinations,
                mode="driving",
                departure_time="now",
                traffic_model="best_guess",
            )

            # Extract travel times
            rows = matrix.get("rows", [])
            if rows and "elements" in rows[0]:
                for i, element in enumerate(rows[0]["elements"]):
                    if element["status"] == "OK" and i < len(stations):
                        stations[i]["drive_time_sec"] = element["duration"]["value"]
                        stations[i]["drive_time_text"] = element["duration"]["text"]
                        stations[i]["drive_distance_m"] = element["distance"]["value"]
                    else:
                        stations[i]["drive_time_sec"] = None
                        stations[i]["drive_time_text"] = "N/A"
                        stations[i]["drive_distance_m"] = None

        except Exception as e:
            logger.warning(f"Failed to get drive times: {e}")
            for station in stations:
                station["drive_time_sec"] = None
                station["drive_time_text"] = "N/A"
                station["drive_distance_m"] = None

    # Add Google Maps URLs
    for station in stations:
        station["maps_url"] = (
            f"https://www.google.com/maps/dir/?api=1&destination={station['lat']},{station['lng']}"
        )

    # Sort by straight-line distance
    by_distance = sorted(stations, key=lambda x: x["distance_m"])

    # Find best by travel time (considering traffic)
    valid_times = [s for s in stations if s.get("drive_time_sec") is not None]
    best_time_option = (
        min(valid_times, key=lambda x: x["drive_time_sec"])
        if valid_times
        else by_distance[0] if by_distance else None
    )

    # Generate reasoning
    reasoning = f"Found {len(stations)} metro/transit station(s). "
    if by_distance and best_time_option:
        nearest_by_distance = by_distance[0]
        if nearest_by_distance["place_id"] == best_time_option["place_id"]:
            reasoning += (
                f"{nearest_by_distance['name']} is both nearest by distance "
                f"({nearest_by_distance['distance_m'] / 1000:.1f} km) and fastest by drive time "
                f"({best_time_option.get('drive_time_text', 'N/A')})."
            )
        else:
            reasoning += (
                f"{nearest_by_distance['name']} is nearest by distance "
                f"({nearest_by_distance['distance_m'] / 1000:.1f} km), but "
                f"{best_time_option['name']} is faster by drive time "
                f"({best_time_option.get('drive_time_text', 'N/A')}) considering current traffic."
            )

    return {
        "by_distance": by_distance[:5],  # Top 5 by distance
        "best_time_option": best_time_option,
        "reasoning": reasoning,
    }
