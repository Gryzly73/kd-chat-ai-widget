"""Voice service wrapper around Yandex SpeechKit REST APIs.

Provides async methods for speech-to-text (transcribe) and text-to-speech
(synthesize).

All public methods are asynchronous and intended to be used by higher-level
service layers (repository pattern / service layer separation).
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

from app.core.config import settings
from app.core.logging import get_logger
from app.services.speech.speech_provider import get_speech_provider
from app.services.utils.audio_utils import (
    async_optimize_audio_for_transcription,
    get_audio_file_properties,
)
from app.services.utils.tmpfile_manager import ITempFileManager
from app.services.utils.tmpfile_manager import (
    temp_file_manager as default_temp_file_manager,
)
from app.services.utils.tts_text import clean_tts_text

logger = get_logger(__name__)


class SpeechService:
    """High-level speech service that delegates to a provider."""

    def __init__(self, temp_file_manager: Optional[ITempFileManager] = None):
        # Do not call async factory at init time; resolve provider in async methods
        self.provider = None
        self.temp_file_manager = temp_file_manager or default_temp_file_manager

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
        try:
            async with self.temp_file_manager.create(suffix=".ogg") as tf_path:
                tmp_path = str(tf_path)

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

                if settings.global_.debug_mode:
                    import asyncio

                    audio_props = await asyncio.to_thread(
                        get_audio_file_properties, audio_to_send
                    )
                    logger.debug(
                        "Optimized audio file properties", **audio_props
                    )

                # Delegate transcription to provider while temp file exists
                raw_result = await provider.transcribe(
                    audio_to_send, lang=lang
                )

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
        except Exception as e:
            logger.exception(
                "Failed to optimize/transcribe audio; falling back to original file",
                error=str(e),
            )
            # Fallback: try transcribing original file
            raw_result = await provider.transcribe(audio_path, lang=lang)
            return self._normalize_transcription(raw_result)

    async def synthesize(
        self,
        text: str,
        output_path: str,
        voice: str = "alena",
        lang: str = "ru-RU",
        fmt: str = "wav",
    ) -> None:
        cleaned_text = clean_tts_text(text)
        provider = await get_speech_provider()
        return await provider.synthesize(
            cleaned_text, output_path, voice=voice, lang=lang, fmt=fmt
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


speech_service = SpeechService(temp_file_manager=default_temp_file_manager)
