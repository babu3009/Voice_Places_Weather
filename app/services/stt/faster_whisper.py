"""faster-whisper local STT client implementation."""

import io
import logging
import shutil
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)


class FasterWhisperClient:
    """Local faster-whisper speech-to-text client."""

    def __init__(self, model_size: str = "base"):
        """
        Initialize faster-whisper client.

        Args:
            model_size: Model size (tiny, base, small, medium, large-v2)

        Raises:
            ImportError: If faster-whisper is not installed
        """
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            raise ImportError(
                "faster-whisper is not installed. Install it in your environment: 'pip install faster-whisper'"
            )

        self.model_size = model_size
        logger.info(f"Loading faster-whisper model: {model_size}")

        # Load model (downloads on first run)
        self.model = WhisperModel(model_size, device="cpu", compute_type="int8")
        logger.info("faster-whisper model loaded")

        # Best-effort check for ffmpeg availability (required to decode audio containers like webm)
        if shutil.which("ffmpeg") is None:
            logger.warning(
                "ffmpeg not found on PATH. faster-whisper may fail to read audio containers (e.g., .webm). "
                "Install ffmpeg and ensure it's available on PATH. On Windows, you can install via winget: "
                "winget install Gyan.FFmpeg or download from https://www.gyan.dev/ffmpeg/builds/"
            )

    async def transcribe(
        self,
        audio_bytes: bytes,
        *,
        language_hint: str = "en",
    ) -> str:
        """
        Transcribe audio using local faster-whisper.

        Args:
            audio_bytes: Audio file bytes
            language_hint: Language hint

        Returns:
            Transcribed text in English

        Raises:
            Exception: On transcription errors
        """
        try:
            # Write bytes to temp file (faster-whisper requires file path)
            with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name

            try:
                # Transcribe
                segments, info = self.model.transcribe(
                    tmp_path,
                    language=language_hint,
                    task="transcribe",
                    beam_size=5,
                )

                # Combine segments
                text = " ".join(segment.text for segment in segments).strip()

                logger.info(f"faster-whisper transcribed: {text[:50]}...")
                return text

            finally:
                # Clean up temp file
                Path(tmp_path).unlink(missing_ok=True)

        except Exception as e:
            # Provide clearer guidance if ffmpeg is likely missing
            msg = str(e)
            if "ffmpeg" in msg.lower() or "No such file or directory: 'ffmpeg'" in msg:
                help_text = (
                    "ffmpeg is required to decode audio for faster-whisper. Install ffmpeg and ensure it's on PATH. "
                    "Windows: winget install Gyan.FFmpeg; macOS: brew install ffmpeg; Linux: use your package manager."
                )
                logger.exception(f"faster-whisper error (ffmpeg missing): {msg}")
                raise Exception(f"Local speech-to-text failed: {msg}. {help_text}")

            logger.exception(f"faster-whisper error: {e}")
            raise Exception(f"Local speech-to-text failed: {e}")
