"""
VLM provider implementations and factory.

This module isolates VLM (vision-language model) providers used by
the image analysis service. It follows the same adapter/factory
pattern as `app.services.ai_providers` to keep provider logic
testable and replaceable.
"""

import asyncio
import json
import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.core.logging import get_logger
from openai import AsyncOpenAI
from pydantic import BaseModel

logger = get_logger(__name__)


def _extract_json_from_text(text: str) -> Optional[Dict[str, Any]]:
    """Extract JSON from text response, handling various formats.

    Tries to find JSON in:
    1. ```json code blocks
    2. Direct JSON objects
    3. JSON arrays
    """
    if not text or not text.strip():
        return None

    # Try to find JSON in code blocks first
    json_block_pattern = r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```"
    match = re.search(json_block_pattern, text, re.DOTALL | re.IGNORECASE)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # Try to find direct JSON object or array
    json_pattern = r"(\{.*?\}|\[.*?\])"
    matches = re.findall(json_pattern, text, re.DOTALL)

    for match in matches:
        try:
            parsed = json.loads(match)
            if isinstance(parsed, (dict, list)):
                return parsed
        except json.JSONDecodeError:
            continue

    return None


class ProviderResponse(BaseModel):
    """Uniform adapter returned by VLM providers.

    - content: main text content extracted from the provider response
    - raw: original provider response object for callers that need full access
    - structured_data: optional JSON data parsed from response (for structured prompts)
    """

    content: str
    raw: Any
    # optional model name/version reported by provider
    model: Optional[str] = None
    # optional structured JSON data parsed from response
    structured_data: Optional[Dict[str, Any]] = None


class BaseVLMProvider(ABC):
    """Abstract interface for VLM provider implementations."""

    @abstractmethod
    async def create_completion(
        self,
        messages: List[Dict[str, Any]],
        temperature: float,
        max_tokens: int,
    ) -> ProviderResponse:
        """Create a multimodal completion and return a ProviderResponse."""


class YandexVLMProvider(BaseVLMProvider):
    """Yandex Cloud VLM provider implementation."""

    def __init__(self) -> None:
        self.client = AsyncOpenAI(
            base_url="https://llm.api.cloud.yandex.net/v1",
            api_key=settings.yandex_vision.api_key,
        )
        self.model = f"gpt://{settings.yandex_vision.folder_id}/{settings.yandex_vision.model}"

    async def create_completion(
        self,
        messages: List[Dict[str, Any]],
        temperature: float,
        max_tokens: int,
    ) -> ProviderResponse:
        try:
            raw = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            try:
                content = raw.choices[0].message.content
            except Exception:
                content = ""

            # Try to extract structured JSON data from response
            structured_data = (
                _extract_json_from_text(content) if content else None
            )

            return ProviderResponse(
                content=content or "",
                raw=raw,
                model=self.model,
                structured_data=structured_data,
            )
        except Exception as e:
            logger.exception(
                "VLM provider (yandex) create_completion failed: %s", str(e)
            )
            raise


class OllamaVLMProvider(BaseVLMProvider):
    """Ollama VLM provider implementation via OpenAI-compatible API."""

    def __init__(self) -> None:
        # Ollama exposes an OpenAI-compatible chat endpoint; we reuse AsyncOpenAI
        self.client = AsyncOpenAI(
            base_url=f"{settings.ollama.url}/v1", api_key="ollama"
        )
        self.model = settings.ollama.vlm_model

    async def create_completion(
        self,
        messages: List[Dict[str, Any]],
        temperature: float,
        max_tokens: int,
    ) -> ProviderResponse:
        try:
            raw = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            try:
                content = raw.choices[0].message.content
            except Exception:
                content = ""

            # Try to extract structured JSON data from response
            structured_data = (
                _extract_json_from_text(content) if content else None
            )

            return ProviderResponse(
                content=content or "",
                raw=raw,
                model=self.model,
                structured_data=structured_data,
            )
        except Exception as e:
            logger.exception(
                "VLM provider (ollama) create_completion failed: %s", str(e)
            )
            raise


# Module-level provider cache and lock
_provider_cache: Dict[str, BaseVLMProvider] = {}
_cache_lock = asyncio.Lock()


async def get_vlm_provider(name: str) -> BaseVLMProvider:
    """Async factory: return VLM provider instance for given name."""
    global _provider_cache
    async with _cache_lock:
        provider = _provider_cache.get(name)
        if provider is not None:
            return provider

        if name == "yandex":
            provider = YandexVLMProvider()
        elif name == "ollama":
            provider = OllamaVLMProvider()
        else:
            raise ValueError(f"Unsupported VLM provider: {name}")

        _provider_cache[name] = provider
        logger.debug("Cached VLM provider instance for name=%s", name)
        return provider


async def clear_provider_cache() -> None:
    """Clear the cached provider instances. Intended for tests and reconfiguration."""
    global _provider_cache
    async with _cache_lock:
        _provider_cache = {}
        logger.debug("Cleared VLM provider cache")


async def get_cached_provider_names() -> list:
    """Return list of provider names currently cached."""
    async with _cache_lock:
        return list(_provider_cache.keys())
