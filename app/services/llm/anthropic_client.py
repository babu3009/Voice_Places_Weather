"""Anthropic Claude LLM client implementation."""

import logging
from typing import Any

from anthropic import AsyncAnthropic

logger = logging.getLogger(__name__)


class AnthropicClient:
    """Anthropic Claude LLM client."""

    def __init__(
        self, api_key: str, model: str = "claude-3-5-sonnet-20241022"
    ):
        """
        Initialize Anthropic client.

        Args:
            api_key: Anthropic API key
            model: Model identifier (e.g., claude-3-5-sonnet-20241022, claude-3-opus-20240229)
        """
        self.client = AsyncAnthropic(api_key=api_key)
        self.model = model
        logger.info(f"Initialized Anthropic client with model: {model}")

    async def generate(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.1,
        max_tokens: int = 1024,
        **kwargs: Any,
    ) -> str:
        """
        Generate text using Anthropic Messages API.

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional API parameters

        Returns:
            Generated text response

        Raises:
            Exception: On API errors
        """
        try:
            # Anthropic requires separating system message
            system_message = None
            user_messages = []

            for msg in messages:
                if msg["role"] == "system":
                    system_message = msg["content"]
                else:
                    user_messages.append(msg)

            response = await self.client.messages.create(
                model=self.model,
                messages=user_messages,  # type: ignore
                system=system_message,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )

            # Extract text from response
            content = response.content[0].text if response.content else ""
            if not content:
                raise ValueError("Anthropic returned empty response")

            logger.debug(f"Anthropic response: {content[:100]}...")
            return content

        except Exception as e:
            logger.exception(f"Anthropic API error: {e}")
            raise
