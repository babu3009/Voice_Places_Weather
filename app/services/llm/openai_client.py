"""OpenAI LLM client implementation."""

import logging
from typing import Any

from openai import AsyncOpenAI

logger = logging.getLogger(__name__)


class OpenAIClient:
    """OpenAI LLM client using Chat Completions API."""

    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        """
        Initialize OpenAI client.

        Args:
            api_key: OpenAI API key
            model: Model identifier (e.g., gpt-4, gpt-4o-mini, gpt-3.5-turbo)
        """
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model
        logger.info(f"Initialized OpenAI client with model: {model}")

    async def generate(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.1,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> str:
        """
        Generate text using OpenAI Chat Completions.

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional API parameters

        Returns:
            Generated text response

        Raises:
            Exception: On API errors
        """
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,  # type: ignore
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )

            content = response.choices[0].message.content
            if content is None:
                raise ValueError("OpenAI returned empty response")

            logger.debug(f"OpenAI response: {content[:100]}...")
            return content

        except Exception as e:
            logger.exception(f"OpenAI API error: {e}")
            raise
