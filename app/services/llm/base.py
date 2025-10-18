"""Base protocol for LLM clients."""

from typing import Any, Protocol


class LLMClient(Protocol):
    """Protocol for LLM client implementations."""

    async def generate(
        self,
        messages: list[dict[str, str]],
        **kwargs: Any,
    ) -> str:
        """
        Generate text from messages.

        Args:
            messages: List of message dicts with 'role' and 'content'
            **kwargs: Additional provider-specific parameters

        Returns:
            Generated text response
        """
        ...
