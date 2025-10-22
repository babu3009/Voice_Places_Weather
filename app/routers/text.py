"""Text query endpoint - process text input with LLM."""

import logging
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field

from app.config import Settings, get_settings
from app.deps import (
    get_google_client,
    get_llm_client,
    get_places_service,
    get_weather_client,
)
from app.services.google.logic import find_metro_options, find_nearest_airport
from app.services.google.maps_client import GoogleMapsClient
from app.services.llm.base import LLMClient
from app.services.llm.planner import PlannerService
from app.services.llm.responder import ResponderService
from app.services.places.places_service import PlacesService
from app.services.weather.logic import get_current_weather
from app.services.weather.weather_client import WeatherClient
from app.utils.location_phrases import is_current_location_phrase

router = APIRouter()
logger = logging.getLogger(__name__)


class TextQueryRequest(BaseModel):
    """Request model for text queries."""

    text: str = Field(..., min_length=1, description="Query text")
    lat: float | None = Field(None, description="Latitude")
    lng: float | None = Field(None, description="Longitude")


@router.post("/text-query")
async def text_query(
    request: TextQueryRequest,
    http_request: Request,
    settings: Annotated[Settings, Depends(get_settings)],
    llm_client: Annotated[LLMClient, Depends(get_llm_client)],
    google_client: Annotated[GoogleMapsClient, Depends(get_google_client)],
    weather_client: Annotated[WeatherClient | None, Depends(get_weather_client)],
    places_service: Annotated[PlacesService, Depends(get_places_service)],
) -> dict[str, Any]:
    """
    Process text query: parse intent with LLM and execute.

    Args:
        request: Text query request
        settings: Application settings
        llm_client: LLM client for intent parsing
        google_client: Google Maps API client

    Returns:
        JSON response with intent and results

    Raises:
        HTTPException: On validation errors or processing failures
    """
    # Use default coordinates if not provided
    user_lat = request.lat if request.lat is not None else settings.DEFAULT_LAT
    user_lng = request.lng if request.lng is not None else settings.DEFAULT_LNG

    logger.info(
        f"Processing text query: '{request.text}', location=({user_lat}, {user_lng})"
    )

    try:
        # Parse intent with LLM
        planner = PlannerService(llm_client)
        plan = await planner.parse_intent(request.text, user_lat, user_lng)

        logger.info(f"Intent: {plan.intent}, Params: {plan.params}")

        # Execute based on intent
        result_data: Any = None
        reasoning: str | None = plan.notes

        if plan.intent == "nearest_airport":
            result_data = await find_nearest_airport(
                google_client,
                plan.params.get("lat", user_lat),
                plan.params.get("lng", user_lng),
            )
            reasoning = result_data.get("reasoning", plan.notes)

        elif plan.intent == "metro_advice":
            result_data = await find_metro_options(
                google_client,
                plan.params.get("lat", user_lat),
                plan.params.get("lng", user_lng),
            )
            reasoning = result_data.get("reasoning", plan.notes)

        elif plan.intent in ("weather_query", "weather"):
            if not weather_client:
                result_data = {
                    "message": "Weather service is not configured. Please add OPENWEATHER_API_KEY to your .env file."
                }
            else:
                # Check if user specified a location name
                location_name = plan.params.get("location_name")
                if location_name and not is_current_location_phrase(location_name):
                    # Geocode via OpenWeather geocoding
                    try:
                        geo = await weather_client.geocode_location(location_name)
                        if geo is None:
                            result_data = {"message": f"Could not find location: {location_name}"}
                        else:
                            result_data = await get_current_weather(
                                weather_client, geo["lat"], geo["lng"]
                            )
                            result_data["location"]["name"] = geo.get("name", location_name)
                            reasoning = f"Weather for {result_data['location']['name']}"
                    except Exception as e:
                        logger.exception(f"Geocoding failed: {e}")
                        result_data = {"message": f"Could not get weather for {location_name}: {str(e)}"}
                else:
                    # Use current location
                    result_data = await get_current_weather(
                        weather_client,
                        plan.params.get("lat", user_lat),
                        plan.params.get("lng", user_lng),
                    )
                    # If a phrase was present, note it; otherwise generic
                    if location_name and is_current_location_phrase(location_name):
                        reasoning = "Weather at your current location"
                    else:
                        reasoning = "Weather at your current location"

                    # Try reverse geocoding to enrich display name
                    try:
                        rev = await weather_client.reverse_geocode(
                            result_data["location"]["lat"], result_data["location"]["lng"]
                        )
                        if rev and rev.get("name"):
                            result_data["location"]["name"] = rev["name"]
                    except Exception:
                        pass

        elif plan.intent == "landmark_info":
            # Get landmark/monument information
            place_name = plan.params.get("place_name")
            if place_name:
                place_info = await places_service.search_place(
                    query=place_name,
                    location=(user_lat, user_lng),
                )
                if place_info:
                    result_data = {
                        "place": place_info,
                        "query_type": plan.params.get("query_type", "info"),
                    }
                    reasoning = f"Information about {place_info.get('name', place_name)}"
                else:
                    result_data = {
                        "message": f"Could not find information about {place_name}"
                    }
            else:
                result_data = {
                    "message": "Please specify which landmark or place you want to know about"
                }

        elif plan.intent == "hotel_search":
            # Search for hotels
            place_name = plan.params.get("place_name")
            location_name = plan.params.get("location_name")

            if place_name:
                # Search for specific hotel by name
                hotel_info = await places_service.search_place(
                    query=f"{place_name} hotel",
                    location=(user_lat, user_lng),
                )
                if hotel_info:
                    result_data = {
                        "place": hotel_info,
                        "query_type": plan.params.get("query_type", "info"),
                        "search_type": "specific",
                    }
                    reasoning = f"Found hotel: {hotel_info.get('name', place_name)}"
                else:
                    result_data = {
                        "message": f"Could not find {place_name} hotel nearby"
                    }
            elif location_name:
                # Find hotels near a landmark
                landmark = await places_service.search_place(
                    query=location_name,
                    location=(user_lat, user_lng),
                )
                if landmark and landmark.get("location"):
                    landmark_loc = landmark["location"]
                    hotels = await places_service.search_hotels_nearby(
                        lat=landmark_loc["lat"],
                        lng=landmark_loc["lng"],
                        radius=3000,  # 3km radius
                    )
                    result_data = {
                        "hotels": hotels,
                        "near": landmark.get("name", location_name),
                        "query_type": "nearby",
                    }
                    reasoning = f"Found {len(hotels)} hotels near {landmark.get('name', location_name)}"
                else:
                    result_data = {
                        "message": f"Could not find location: {location_name}"
                    }
            else:
                # Find hotels near current location
                hotels = await places_service.search_hotels_nearby(
                    lat=user_lat,
                    lng=user_lng,
                    radius=5000,  # 5km radius
                )
                result_data = {
                    "hotels": hotels,
                    "query_type": "nearby",
                }
                reasoning = f"Found {len(hotels)} hotels near your location"

        elif plan.intent == "chit_chat":
            result_data = {"message": plan.notes}

        else:
            result_data = {
                "message": "I'm not sure how to help with that. Try asking about nearby airports, metro stations, weather, landmarks, or hotels."
            }

        # Optional step: produce a conversational assistant reply via LLM
        persona = http_request.headers.get("X-Assistant-Persona") or None
        responder = ResponderService(llm_client)
        assistant_message = await responder.generate_reply(
            user_text=request.text,
            intent=plan.intent,
            result_data=result_data,
            reasoning=reasoning,
            persona=persona,
        )

        return {
            "text": request.text,
            "intent": plan.intent,
            "data": result_data,
            "reasoning": reasoning,
            "assistant_message": assistant_message,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Text query processing failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process text query: {str(e)}",
        )
