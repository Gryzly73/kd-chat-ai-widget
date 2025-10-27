"""Voice service wrapper around Yandex SpeechKit REST APIs.

Provides async methods for speech-to-text (transcribe) and text-to-speech
(synthesize).

All public methods are asynchronous and intended to be used by higher-level
service layers (repository pattern / service layer separation).
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from app.core.config import settings
from app.core.logging import get_logger
from app.services.speech.speech_provider import get_speech_provider
from app.services.utils.audio_utils import (
    get_audio_file_properties,
    async_optimize_audio_for_transcription,
)

logger = get_logger(__name__)


class SpeechService:
    """High-level speech service that delegates to a provider."""

    def __init__(self):
        # Do not call async factory at init time; resolve provider in async methods
        self.provider = None

    async def transcribe(self, audio_path: str, lang: str = "ru-RU") -> str:
        provider = await get_speech_provider()

        if settings.global_.debug_mode:
            # get_audio_file_properties can perform I/O and call ffmpeg; run it off the event loop
            import asyncio

            audio_props = await asyncio.to_thread(
                get_audio_file_properties, audio_path
            )
            logger.debug("Audio file properties", **audio_props)

        # Prepare optimized temporary file for transcription (mono, 16kHz, 16-bit)
        tmp_path = None
        try:
            from tempfile import NamedTemporaryFile

            with NamedTemporaryFile(suffix=".ogg", delete=False) as tf:
                tmp_path = tf.name

            optimized = await async_optimize_audio_for_transcription(
                audio_path,
                tmp_path,
                sample_rate=16000,
                bitrate_k=64,
                codec="libopus",
            )
            if optimized:
                audio_to_send = tmp_path
            else:
                audio_to_send = audio_path
        except Exception as e:
            logger.exception(
                "Failed to optimize audio for transcription; using original file",
                error=str(e),
            )
            audio_to_send = audio_path

        if settings.global_.debug_mode:
            import asyncio

            audio_props = await asyncio.to_thread(
                get_audio_file_properties, audio_to_send
            )
            logger.debug("Optimized audio file properties", **audio_props)

        # Delegate transcription to provider and ensure temporary file cleanup
        try:
            raw_result = await provider.transcribe(audio_to_send, lang=lang)

            # Normalize transcription using helper
            result = self._normalize_transcription(raw_result)

            logger.debug(
                f"Transcribed audio file to text: {result}",
                audio_path=audio_path,
                lang=lang,
            )
            # If normalization changed the output, log original for debugging
            if raw_result and raw_result.strip() != result:
                logger.debug(
                    "Transcription normalized",
                    raw_result=raw_result,
                    normalized=result,
                )

            return result
        finally:
            # Remove temporary optimized file if it was created
            try:
                if tmp_path and tmp_path != audio_path:
                    Path(tmp_path).unlink(missing_ok=True)
            except Exception as e:
                logger.debug(
                    "Failed to remove temporary optimized audio file",
                    tmp_path=tmp_path,
                    error=str(e),
                )

    async def synthesize(
        self,
        text: str,
        output_path: str,
        voice: str = "alena",
        lang: str = "ru-RU",
        fmt: str = "wav",
    ) -> None:
        provider = await get_speech_provider()
        return await provider.synthesize(
            text, output_path, voice=voice, lang=lang, fmt=fmt
        )

    def _normalize_transcription(self, raw_result: Optional[str]) -> str:
        """Normalize raw transcription: trim and collapse doubled phrases.

        Best-effort; never raise.
        """
        result = (raw_result or "").strip()
        try:
            # Collapse repeated adjacent words/phrases by simple heuristic:
            # split by whitespace and if the sequence is composed of two equal halves
            # assume duplication and keep only one half. This covers common doubled
            # responses from some STT providers.
            tokens = result.split()
            if tokens:
                n = len(tokens)
                if n % 2 == 0:
                    half = n // 2
                    if tokens[:half] == tokens[half:]:
                        result = " ".join(tokens[:half])
        except Exception:
            # Best-effort normalization; do not fail transcription on error
            logger.exception("Normalization of transcribed text failed")

        return result


speech_service = SpeechService()
