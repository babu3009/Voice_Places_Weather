"""Vosk local STT client implementation."""

import io
import json
import logging
import tempfile
import wave
from pathlib import Path

logger = logging.getLogger(__name__)


class VoskClient:
    """Local Vosk speech-to-text client."""

    def __init__(self, model_path: str):
        """
        Initialize Vosk client.

        Args:
            model_path: Path to Vosk model directory

        Raises:
            ImportError: If vosk is not installed
            FileNotFoundError: If model path does not exist
        """
        try:
            from vosk import Model, KaldiRecognizer
        except ImportError:
            raise ImportError(
                "Vosk not installed. Install with: pip install vosk"
            )

        if not Path(model_path).exists():
            raise FileNotFoundError(
                f"Vosk model not found at {model_path}. "
                "Download from https://alphacephei.com/vosk/models"
            )

        self.model_path = model_path
        logger.info(f"Loading Vosk model from: {model_path}")

        self.model = Model(model_path)
        self.KaldiRecognizer = KaldiRecognizer
        logger.info("Vosk model loaded")

    async def transcribe(
        self,
        audio_bytes: bytes,
        *,
        language_hint: str = "en",
    ) -> str:
        """
        Transcribe audio using local Vosk.

        Args:
            audio_bytes: Audio file bytes (WAV format preferred)
            language_hint: Language hint (ignored, model-specific)

        Returns:
            Transcribed text

        Raises:
            Exception: On transcription errors
        """
        try:
            # Vosk requires WAV format, 16kHz mono
            # For simplicity, assume input is already compatible
            # In production, use pydub or ffmpeg to convert

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name

            try:
                with wave.open(tmp_path, "rb") as wf:
                    if wf.getnchannels() != 1 or wf.getsampwidth() != 2:
                        logger.warning(
                            "Audio should be mono 16-bit PCM for best results"
                        )

                    recognizer = self.KaldiRecognizer(self.model, wf.getframerate())

                    results = []
                    while True:
                        data = wf.readframes(4000)
                        if len(data) == 0:
                            break
                        if recognizer.AcceptWaveform(data):
                            result = json.loads(recognizer.Result())
                            if "text" in result:
                                results.append(result["text"])

                    # Get final result
                    final_result = json.loads(recognizer.FinalResult())
                    if "text" in final_result:
                        results.append(final_result["text"])

                    text = " ".join(results).strip()

                    logger.info(f"Vosk transcribed: {text[:50]}...")
                    return text

            finally:
                Path(tmp_path).unlink(missing_ok=True)

        except Exception as e:
            logger.exception(f"Vosk error: {e}")
            raise Exception(f"Local speech-to-text failed: {e}")
