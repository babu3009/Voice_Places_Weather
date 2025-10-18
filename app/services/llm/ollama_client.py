"""Ollama local LLM client implementation."""

import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class OllamaClient:
    """Ollama local LLM client via HTTP API."""

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3:8b"):
        """
        Initialize Ollama client.

        Args:
            base_url: Ollama server URL
            model: Model identifier (e.g., llama3:8b, phi3, mistral)
        """
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.client = httpx.AsyncClient(timeout=120.0)
        logger.info(f"Initialized Ollama client with model: {model} at {base_url}")

    async def generate(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.1,
        **kwargs: Any,
    ) -> str:
        """
        Generate text using Ollama chat API.

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature
            **kwargs: Additional API parameters

        Returns:
            Generated text response

        Raises:
            Exception: On API errors or connection failures
        """
        try:
            payload = {
                "model": self.model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                },
            }
            payload.update(kwargs)

            response = await self.client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )
            response.raise_for_status()

            data = response.json()
            content = data.get("message", {}).get("content", "")

            if not content:
                raise ValueError("Ollama returned empty response")

            logger.debug(f"Ollama response: {content[:100]}...")
            return content

        except httpx.HTTPError as e:
            logger.exception(f"Ollama HTTP error: {e}")
            raise Exception(f"Failed to connect to Ollama at {self.base_url}: {e}")
        except Exception as e:
            logger.exception(f"Ollama API error: {e}")
            raise

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.client.aclose()
