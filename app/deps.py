"""Dependency injection utilities for FastAPI routes."""

from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.config import Settings, get_settings
from app.services.google.maps_client import GoogleMapsClient
from app.services.llm.anthropic_client import AnthropicClient
from app.services.llm.base import LLMClient
from app.services.llm.ollama_client import OllamaClient
from app.services.llm.openai_client import OpenAIClient
from app.services.places.places_service import PlacesService
from app.services.stt.base import STTClient
from app.services.stt.faster_whisper import FasterWhisperClient
from app.services.stt.openai_whisper import OpenAIWhisperClient
from app.services.stt.vosk_client import VoskClient
from app.services.weather.weather_client import WeatherClient


def get_llm_client(
    settings: Annotated[Settings, Depends(get_settings)],
    x_llm_provider: str | None = Header(None, alias="X-LLM-Provider"),
    x_llm_model: str | None = Header(None, alias="X-LLM-Model"),
) -> LLMClient:
    """
    Get LLM client based on configuration or request headers.

    Args:
        settings: Application settings
        x_llm_provider: Optional provider override from header
        x_llm_model: Optional model override from header

    Returns:
        LLMClient instance

    Raises:
        HTTPException: If provider is unknown or configuration is invalid
    """
    provider = x_llm_provider or settings.LLM_PROVIDER
    model = x_llm_model or settings.LLM_MODEL

    try:
        if provider == "openai":
            if not settings.OPENAI_API_KEY:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="OpenAI API key not configured",
                )
            return OpenAIClient(api_key=settings.OPENAI_API_KEY, model=model)

        elif provider == "anthropic":
            if not settings.ANTHROPIC_API_KEY:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Anthropic API key not configured",
                )
            return AnthropicClient(api_key=settings.ANTHROPIC_API_KEY, model=model)

        elif provider == "ollama":
            return OllamaClient(base_url=settings.OLLAMA_BASE_URL, model=model)

        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown LLM provider: {provider}",
            )

    except Exception as e:
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed to initialize LLM client: {str(e)}",
        )


def get_stt_client(
    settings: Annotated[Settings, Depends(get_settings)],
) -> STTClient:
    """
    Get STT client based on configuration.

    Args:
        settings: Application settings

    Returns:
        STTClient instance

    Raises:
        HTTPException: If provider is unknown or configuration is invalid
    """
    try:
        if settings.STT_PROVIDER == "openai_whisper_api":
            if not settings.OPENAI_API_KEY:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="OpenAI API key not configured for Whisper",
                )
            return OpenAIWhisperClient(
                api_key=settings.OPENAI_API_KEY,
                model=settings.STT_MODEL,
            )

        elif settings.STT_PROVIDER == "faster_whisper_local":
            return FasterWhisperClient(model_size=settings.STT_MODEL)

        elif settings.STT_PROVIDER == "vosk_local":
            return VoskClient(model_path=settings.STT_MODEL)

        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown STT provider: {settings.STT_PROVIDER}",
            )

    except Exception as e:
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed to initialize STT client: {str(e)}",
        )


def get_google_client(
    settings: Annotated[Settings, Depends(get_settings)],
) -> GoogleMapsClient:
    """
    Get Google Maps client.

    Args:
        settings: Application settings

    Returns:
        GoogleMapsClient instance

    Raises:
        HTTPException: If API key is not configured
    """
    if not settings.GOOGLE_MAPS_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google Maps API key not configured",
        )

    return GoogleMapsClient(api_key=settings.GOOGLE_MAPS_API_KEY)


def get_weather_client(
    settings: Annotated[Settings, Depends(get_settings)],
) -> WeatherClient | None:
    """
    Get OpenWeatherMap client if API key is configured.

    Args:
        settings: Application settings

    Returns:
        WeatherClient instance or None if not configured
    """
    if not settings.OPENWEATHER_API_KEY:
        return None

    return WeatherClient(api_key=settings.OPENWEATHER_API_KEY)


def get_places_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> PlacesService:
    """
    Get Places Service client.

    Args:
        settings: Application settings

    Returns:
        PlacesService instance

    Raises:
        HTTPException: If API key is not configured
    """
    if not settings.GOOGLE_MAPS_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google Maps API key not configured",
        )

    return PlacesService(api_key=settings.GOOGLE_MAPS_API_KEY)
