"""Application configuration using Pydantic settings."""

from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "voice-places"
    DEBUG: bool = False
    CORS_ORIGINS: str = "http://localhost:8000"

    # LLM Configuration
    # Provider selection: openai, anthropic, or ollama
    LLM_PROVIDER: Literal["openai", "anthropic", "ollama"] = "openai"
    
    # Model name for selected provider
    # OpenAI: gpt-4o, gpt-4o-mini, gpt-4-turbo, gpt-3.5-turbo
    # Anthropic: claude-3-5-sonnet-20241022, claude-3-opus-20240229, etc.
    # Ollama: llama2, mistral, codellama, or any local model
    LLM_MODEL: str = "gpt-4o-mini"
    
    # API Keys (required only for selected provider)
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    OLLAMA_BASE_URL: str = "http://localhost:11434"

    # Speech-to-Text Configuration
    # Provider selection: openai_whisper_api or faster_whisper_local
    STT_PROVIDER: Literal["openai_whisper_api", "faster_whisper_local", "vosk_local"] = (
        "openai_whisper_api"
    )
    
    # Model name for selected provider
    # openai_whisper_api: whisper-1 (only option)
    # faster_whisper_local: tiny, base, small, medium, large-v2, large-v3
    STT_MODEL: str = "whisper-1"

    # Google Maps Platform
    GOOGLE_MAPS_API_KEY: str = Field(..., description="Google Maps API key (required)")
    DEFAULT_LAT: float = 12.9716
    DEFAULT_LNG: float = 77.5946

    # OpenWeatherMap API
    OPENWEATHER_API_KEY: str = Field(
        default="", description="OpenWeatherMap API key for weather queries"
    )

    # Security & Limits
    MAX_AUDIO_SIZE_MB: int = 25

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    @property
    def max_audio_size_bytes(self) -> int:
        """Convert max audio size from MB to bytes."""
        return self.MAX_AUDIO_SIZE_MB * 1024 * 1024


# Global settings instance (loaded once at startup)
settings: Settings | None = None


def get_settings() -> Settings:
    """Get or create global settings instance."""
    global settings
    if settings is None:
        settings = Settings()  # type: ignore
    return settings
