"""OpenAI Whisper API STT client implementation."""

import io
import logging

from openai import AsyncOpenAI

logger = logging.getLogger(__name__)


class OpenAIWhisperClient:
    """OpenAI Whisper API speech-to-text client."""

    def __init__(self, api_key: str, model: str = "whisper-1"):
        """
        Initialize OpenAI Whisper client.

        Args:
            api_key: OpenAI API key
            model: Whisper model identifier
        """
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model
        logger.info(f"Initialized OpenAI Whisper client with model: {model}")

    async def transcribe(
        self,
        audio_bytes: bytes,
        *,
        language_hint: str = "en",
    ) -> str:
        """
        Transcribe audio using OpenAI Whisper API.

        Args:
            audio_bytes: Audio file bytes (webm, wav, mp3, etc.)
            language_hint: Language hint (always translates to English)

        Returns:
            Transcribed text in English

        Raises:
            Exception: On API errors
        """
        try:
            # Create file-like object from bytes
            audio_file = io.BytesIO(audio_bytes)
            audio_file.name = "audio.webm"  # Whisper auto-detects format

            # Transcribe and translate to English
            response = await self.client.audio.transcriptions.create(
                model=self.model,
                file=audio_file,
                language=language_hint,
                response_format="text",
            )

            text = response.strip() if isinstance(response, str) else str(response).strip()

            logger.info(f"Whisper transcribed: {text[:50]}...")
            return text

        except Exception as e:
            logger.exception(f"OpenAI Whisper API error: {e}")
            raise Exception(f"Speech-to-text failed: {e}")
