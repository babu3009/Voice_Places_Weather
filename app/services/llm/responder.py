"""LLM responder to turn structured results into a natural assistant reply."""

from __future__ import annotations

import json
from typing import Any

from app.services.llm.base import LLMClient


PERSONA_STYLES = {
    "friendly": "Warm, encouraging, and clear. Use simple words.",
    "concise": "Brief and to the point. Avoid extra adjectives.",
    "expert": "Professional and precise. Use correct terminology succinctly.",
    "enthusiastic": "Upbeat and energetic. Keep it positive without exaggeration.",
    "calm": "Relaxed and reassuring. Maintain a steady, neutral tone.",
}


class ResponderService:
    """Generate a short human-like reply from API data for TTS playback."""

    SYSTEM_PROMPT = (
        "You are a helpful voice assistant that summarizes structured app results "
        "into a short, human reply suitable for text-to-speech. Keep it conversational, "
        "accurate, and 1 to 3 sentences. Prefer ~25-80 words total. Avoid reading raw numbers "
        "if they’re not useful. If travel time is present, include it simply. If weather, include "
        "conditions and temperature. If hotels/landmarks, name the place and one key detail. "
        "Do not fabricate facts beyond the provided data."
    )

    def __init__(self, llm_client: LLMClient) -> None:
        self.llm_client = llm_client

    async def generate_reply(
        self,
        *,
        user_text: str,
        intent: str,
        result_data: dict[str, Any] | Any,
        reasoning: str | None = None,
        persona: str | None = None,
    ) -> str:
        """Create a short assistant message from the structured result.

        Args:
            user_text: Original user query text.
            intent: Classified intent string.
            result_data: Structured result object to be summarized.
            reasoning: Optional reasoning/context.
            persona: Optional style persona key.

        Returns:
            Short assistant reply string.
        """
        style = PERSONA_STYLES.get(persona or "concise", PERSONA_STYLES["concise"])

        # Pack minimal-but-sufficient context for the LLM
        payload = {
            "intent": intent,
            "user_text": user_text,
            "reasoning": reasoning,
            "data": result_data,
            "style": style,
        }

        messages = [
            {"role": "system", "content": self.SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "Summarize the following for the user in the requested style. "
                    "Return only the final assistant message, no preface or bullets.\n\n"
                    f"JSON:\n{json.dumps(payload, ensure_ascii=False)}"
                ),
            },
        ]

        text = await self.llm_client.generate(messages, temperature=0.6, max_tokens=180)
        # Trim any leading/trailing quotes or code fences that some models add
        text = text.strip().strip("`").strip()
        return text
