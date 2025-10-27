import asyncio
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Optional

import httpx
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class BaseSpeechProvider(ABC):
    """Abstract provider interface for Speech operations."""

    @abstractmethod
    async def transcribe(self, audio_path: str, lang: str = "ru-RU") -> str:
        raise NotImplementedError

    @abstractmethod
    async def synthesize(
        self,
        text: str,
        output_path: str,
        voice: str = "alena",
        lang: str = "ru-RU",
        fmt: str = "wav",
    ) -> None:
        raise NotImplementedError


class YandexProvider(BaseSpeechProvider):
    """Provider using Yandex SpeechKit REST APIs."""

    def __init__(self):
        self.api_key = settings.yandex_speech.api_key
        self.folder_id = settings.yandex_speech.folder_id

    async def transcribe(self, audio_path: str, lang: str = "ru-RU") -> str:
        """Transcribe an audio file to text."""
        logger.debug(
            "Transcribing audio file to text", audio_path=audio_path, lang=lang
        )
        url = settings.yandex_speech.transcribe_url
        headers = {
            "Authorization": f"Api-Key {self.api_key}",
            "Content-Type": "application/octet-stream",
        }
        params = {"folderId": self.folder_id, "lang": lang}

        audio_file = Path(audio_path)
        if not audio_file.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        data = audio_file.read_bytes()

        timeout = httpx.Timeout(120.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(
                url, params=params, headers=headers, content=data
            )
            resp.raise_for_status()
            payload = resp.json()

        # Log raw payload for debugging duplication issues
        logger.debug("Yandex transcribe payload", payload=payload)

        return payload.get("result", "")

    async def synthesize(
        self,
        text: str,
        output_path: str,
        voice: str = "alena",
        lang: str = "ru-RU",
        fmt: str = "wav",
    ) -> None:
        """Synthesize text to audio and save to file."""
        url = settings.yandex_speech.synthesize_url
        logger.info(
            "Synthesizing text to audio",
            text=text,
            output_path=output_path,
            voice=voice,
            lang=lang,
            fmt=fmt,
            url=url,
            folder_id=self.folder_id,
        )
        headers = {"Authorization": f"Api-Key {self.api_key}"}
        # Yandex TTS API expects form-encoded data, not JSON
        data = {"text": text, "lang": lang, "voice": voice, "format": fmt}
        params = {"folderId": self.folder_id, "lang": lang}

        timeout = httpx.Timeout(120.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(
                url, params=params, headers=headers, data=data
            )
            try:
                resp.raise_for_status()
            except httpx.HTTPStatusError:
                logger.error(
                    "TTS request failed",
                    status_code=getattr(resp, "status_code", None),
                    text=getattr(resp, "text", None),
                )
                raise

            # Log response details for debugging
            logger.info(
                "TTS response received",
                status_code=resp.status_code,
                content_length=len(resp.content),
                content_type=resp.headers.get("content-type"),
            )

            # Check if we received actual audio content
            if not resp.content:
                logger.error("TTS API returned empty content")
                raise ValueError("TTS API returned empty audio content")

            out_path = Path(output_path)
            out_path.write_bytes(resp.content)

            logger.debug(
                "Audio file saved successfully",
                output_path=output_path,
                file_size=len(resp.content),
            )


class OtherSpeechProvider(BaseSpeechProvider):
    """Provider using other Speech services."""

    def __init__(self):
        self.api_url = settings.other_speech.api_url
        self.api_timeout = settings.other_speech.api_timeout

    async def transcribe(self, audio_path: str, lang: str = "ru-RU") -> str:
        """Send audio file to external transcription API and return text.

        This implementation opens the file, posts it as multipart/form-data
        and normalizes possible response shapes into a single string result.
        """
        logger.debug(
            "Sending audio file for transcription", audio_path=audio_path
        )

        audio_file = Path(audio_path)
        if not audio_file.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        timeout = httpx.Timeout(self.api_timeout)
        try:
            # Open file in binary mode and let httpx build multipart/form-data
            with audio_file.open("rb") as fh:
                files = {
                    "audio": (audio_file.name, fh, "application/octet-stream")
                }
                async with httpx.AsyncClient(timeout=timeout) as client:
                    resp = await client.post(self.api_url, files=files)
                    resp.raise_for_status()

                    try:
                        payload = resp.json()
                    except ValueError:
                        # Non-JSON response
                        logger.error(
                            "Non-JSON response from transcription API",
                            status_code=getattr(resp, "status_code", None),
                            text=getattr(resp, "text", None),
                        )
                        raise

            # Try common keys returned by different transcribers
            if isinstance(payload, dict):
                for key in (
                    "text",
                    "transcribed_text",
                    "result",
                    "transcription",
                ):
                    if payload.get(key):
                        return payload.get(key, "")

            # If payload is a string, return it directly
            if isinstance(payload, str):
                return payload

            logger.warning(
                "Transcription API returned no recognized text fields",
                response=payload,
            )
            return ""

        except httpx.TimeoutException:
            error_msg = f"Timeout while calling transcription API ({self.api_timeout} sec)"
            logger.error(error_msg)
            raise
        except httpx.HTTPStatusError as e:
            logger.error(
                "Transcription API returned HTTP error",
                status_code=getattr(e.response, "status_code", None),
                text=getattr(e.response, "text", None),
            )
            raise
        except Exception as e:
            logger.exception(
                "Failed to transcribe audio via external API", error=str(e)
            )
            raise

    async def synthesize(self, *args, **kwargs) -> None:
        return None


# Module-level speech provider cache and lock
_speech_provider_cache: Dict[str, BaseSpeechProvider] = {}
_speech_cache_lock = asyncio.Lock()


async def get_speech_provider() -> BaseSpeechProvider:
    """Async factory: return provider instance for given name.

    Cached per provider name to avoid re-creating heavy provider objects.
    """
    global _speech_provider_cache
    provider_name = settings.ai.speech_provider
    async with _speech_cache_lock:
        provider = _speech_provider_cache.get(provider_name)
        if provider is not None:
            return provider

        if provider_name == "yandex":
            provider = YandexProvider()
        elif provider_name == "other":
            provider = OtherSpeechProvider()
        else:
            provider = YandexProvider()

        _speech_provider_cache[provider_name] = provider
        logger.debug(
            f"Cached speech provider instance for name={provider_name}"
        )
        return provider


async def clear_provider_cache() -> None:
    """Clear the cached provider instances. Intended for tests and reconfiguration."""
    global _speech_provider_cache
    async with _speech_cache_lock:
        _speech_provider_cache = {}
        logger.debug("Cleared speech provider cache")


async def get_cached_provider_names() -> List[str]:
    """Return list of provider names currently cached."""
    async with _speech_cache_lock:
        return list(_speech_provider_cache.keys())
