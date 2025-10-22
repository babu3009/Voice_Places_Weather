"""LLM-based intent planner for routing user queries."""

import json
import logging
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

from app.services.llm.base import LLMClient

logger = logging.getLogger(__name__)


class IntentPlan(BaseModel):
    """Parsed intent from user query."""

    intent: Literal[
        "nearest_airport",
        "metro_advice",
        "weather_query",
        "weather",
        "landmark_info",
        "hotel_search",
        "chit_chat",
        "unknown",
    ] = Field(description="Classified intent")
    params: dict[str, Any] = Field(
        default_factory=dict,
        description="Extracted parameters (lat, lng, transport_mode, location_name, place_name, query_type, etc.)",
    )
    notes: str = Field(
        default="",
        description="Reasoning or additional context",
    )


class PlannerService:
    """Service for parsing user intent using LLM."""

    SYSTEM_PROMPT = """You are a routing assistant for a location-based query system. 
Your job is to analyze user queries and determine their intent with CONTEXT AWARENESS.

Available intents:
1. "nearest_airport" - User wants to find nearby airports
2. "metro_advice" - User wants metro/subway/transit station information
3. "weather" - User asks about weather/temperature/conditions (alias accepted: "weather_query")
4. "landmark_info" - User asks about famous places, monuments, tourist attractions, historical sites
5. "hotel_search" - User asks about hotels, accommodations, availability, booking
6. "chit_chat" - General conversation not related to places or weather
7. "unknown" - Cannot determine intent

CRITICAL CONTEXT RULES:
- "Taj Mahal" = landmark_info (famous monument)
- "Taj Hotel" or "hotel near Taj Mahal" = hotel_search (accommodation)
- "Eiffel Tower" = landmark_info (monument)
- "hotels near Eiffel Tower" = hotel_search
- "Liberty" alone = could be landmark, use context
- Any mention of: rooms, booking, stay, accommodation, check-in = hotel_search
- Any mention of: monument, tourist spot, historical, visit, attraction = landmark_info

CRITICAL: You must respond with ONLY valid JSON matching this schema:
{
    "intent": "nearest_airport" | "metro_advice" | "weather" | "weather_query" | "landmark_info" | "hotel_search" | "chit_chat" | "unknown",
  "params": {
    "lat": number,
    "lng": number,
    "transport_mode": "driving" | "walking" | "transit",
    "location_name": "optional place name",
    "place_name": "specific place/landmark/hotel name",
    "query_type": "info" | "directions" | "reviews" | "availability"
  },
  "notes": "brief reasoning or context"
}

Examples:

User: "Tell me about Taj Mahal"
Response: {"intent": "landmark_info", "params": {"place_name": "Taj Mahal", "query_type": "info"}, "notes": "User wants information about the famous monument"}

User: "Find me a Taj Hotel"
Response: {"intent": "hotel_search", "params": {"place_name": "Taj Hotel", "query_type": "availability", "lat": 12.97, "lng": 77.59}, "notes": "User looking for Taj Hotel accommodation"}

User: "Hotels near Taj Mahal"
Response: {"intent": "hotel_search", "params": {"location_name": "Taj Mahal", "query_type": "availability"}, "notes": "User wants hotels near the landmark"}

User: "Nearest airport"
Response: {"intent": "nearest_airport", "params": {"lat": 12.97, "lng": 77.59}, "notes": "User wants closest airport"}

User: "How's the weather in Paris?"
Response: {"intent": "weather", "params": {"location_name": "Paris"}, "notes": "User wants weather for specific city"}

User: "Tell me about Statue of Liberty"
Response: {"intent": "landmark_info", "params": {"place_name": "Statue of Liberty", "query_type": "info"}, "notes": "User wants landmark information"}

User: "Room availability at Marriott"
Response: {"intent": "hotel_search", "params": {"place_name": "Marriott", "query_type": "availability", "lat": 12.97, "lng": 77.59}, "notes": "User checking hotel availability"}

User: "What is the Eiffel Tower?"
Response: {"intent": "landmark_info", "params": {"place_name": "Eiffel Tower", "query_type": "info"}, "notes": "User asking about famous landmark"}

IMPORTANT: 
- Use context clues to distinguish landmarks from hotels
- Keywords: "book", "stay", "room", "hotel" → hotel_search
- Keywords: "monument", "tourist", "historical", "about", "visit" → landmark_info
- Always include place_name when user mentions specific place
- Set query_type based on what user is asking (info, availability, reviews, directions)
- Keep notes brief (one sentence)
- If the user implies their current location (e.g., "here", "near me", "current location"), DO NOT set "location_name" to those phrases—just use lat/lng in params.
- Output ONLY the JSON, no other text"""

    def __init__(self, llm_client: LLMClient):
        """
        Initialize planner service.

        Args:
            llm_client: LLM client instance
        """
        self.llm_client = llm_client

    async def parse_intent(
        self,
        user_text: str,
        lat: float,
        lng: float,
    ) -> IntentPlan:
        """
        Parse user intent from text using LLM.

        Args:
            user_text: User's query text
            lat: User's latitude
            lng: User's longitude

        Returns:
            Parsed intent plan

        Raises:
            ValueError: If LLM returns invalid JSON
        """
        # Build user message with context
        user_message = f"""User location: ({lat}, {lng})
User query: "{user_text}"

Analyze the query and return JSON with the intent and parameters."""

        messages = [
            {"role": "system", "content": self.SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ]

        try:
            # Get LLM response
            response = await self.llm_client.generate(
                messages,
                temperature=0.1,
                max_tokens=300,
            )

            logger.debug(f"LLM planner raw response: {response}")

            # Extract JSON from response (handle markdown code blocks)
            json_str = response.strip()
            if json_str.startswith("```"):
                # Remove markdown code fences
                lines = json_str.split("\n")
                json_str = "\n".join(
                    line
                    for line in lines
                    if not line.strip().startswith("```")
                )

            # Parse JSON
            try:
                data = json.loads(json_str)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse LLM JSON: {json_str}")
                # Fallback: try to find JSON in response
                start = json_str.find("{")
                end = json_str.rfind("}") + 1
                if start >= 0 and end > start:
                    json_str = json_str[start:end]
                    data = json.loads(json_str)
                else:
                    raise ValueError(f"LLM returned invalid JSON: {e}")

            # Ensure params include location
            if "params" not in data:
                data["params"] = {}
            data["params"]["lat"] = lat
            data["params"]["lng"] = lng

            # Normalize alias intents for backward compatibility
            # Prefer internal canonical value "weather_query" even if LLM returns "weather"
            if isinstance(data, dict) and data.get("intent") == "weather":
                data["intent"] = "weather_query"

            # Validate with Pydantic
            plan = IntentPlan(**data)
            logger.info(f"Parsed intent: {plan.intent}")
            return plan

        except ValidationError as e:
            logger.error(f"Intent validation failed: {e}")
            # Return unknown intent as fallback
            return IntentPlan(
                intent="unknown",
                params={"lat": lat, "lng": lng},
                notes=f"Could not parse intent: {str(e)}",
            )
        except Exception as e:
            logger.exception(f"Intent parsing error: {e}")
            raise ValueError(f"Failed to parse intent: {e}")
