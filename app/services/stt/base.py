"""Base protocol for STT clients."""

from typing import Protocol


class STTClient(Protocol):
    """Protocol for speech-to-text client implementations."""

    async def transcribe(
        self,
        audio_bytes: bytes,
        *,
        language_hint: str = "en",
    ) -> str:
        """
        Transcribe audio to text.

        Args:
            audio_bytes: Audio file bytes
            language_hint: Language hint (ISO 639-1 code)

        Returns:
            Transcribed text in English
        """
        ...
