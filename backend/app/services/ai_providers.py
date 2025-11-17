"""
AI provider implementations and factory.
"""

import asyncio
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.core.logging import get_logger
from openai import AsyncOpenAI
from pydantic import BaseModel

logger = get_logger(__name__)


class ProviderResponse(BaseModel):
    """Uniform adapter returned by AI providers.

    - content: main text content extracted from the provider response
    - raw: original provider response object for callers that need full access
    """

    content: str
    raw: Any
    # optional model name/version reported by provider
    model: Optional[str] = None


class BaseAIProvider(ABC):
    """Abstract interface for AI provider implementations."""

    @abstractmethod
    async def create_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> ProviderResponse:
        """Create a completion for the given messages and return a ProviderResponse."""


class YandexProvider(BaseAIProvider):
    """Yandex Cloud LLM provider implementation."""

    def __init__(self) -> None:
        self.client = AsyncOpenAI(
            base_url="https://llm.api.cloud.yandex.net/v1",
            api_key=settings.yandexai.api_key,
        )
        self.model = f"gpt://{settings.yandexai.folder_id}/{settings.yandexai.model}/latest"

    async def create_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> Any:
        """Forward request to Yandex-compatible AsyncOpenAI client."""

        logger.debug(
            "Creating completion",
            extra={
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
        )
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
        return ProviderResponse(content=content, raw=raw, model=self.model)


class OllamaProvider(BaseAIProvider):
    """Ollama provider implementation (via OpenAI-compatible client)."""

    def __init__(self) -> None:
        self.client = AsyncOpenAI(
            base_url=f"{settings.ollama.url}/v1", api_key="ollama"
        )
        self.model = settings.ollama.model

    async def create_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> Any:
        """Forward request to Ollama via AsyncOpenAI client."""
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
        return ProviderResponse(content=content, raw=raw, model=self.model)


async def get_provider(name: str) -> BaseAIProvider:
    """Async factory: return provider instance for given name."""
    global _provider_cache
    async with _cache_lock:
        provider = _provider_cache.get(name)
        if provider is not None:
            return provider

        if name == "yandex":
            provider = YandexProvider()
        elif name == "ollama":
            provider = OllamaProvider()
        else:
            raise ValueError(f"Unsupported AI provider: {name}")

        _provider_cache[name] = provider
        logger.debug("Cached AI provider instance for name=%s", name)
        return provider


# Module-level provider cache and lock
_provider_cache: Dict[str, BaseAIProvider] = {}
_cache_lock = asyncio.Lock()


async def clear_provider_cache() -> None:
    """Clear the cached provider instances. Intended for tests and reconfiguration."""
    global _provider_cache
    async with _cache_lock:
        _provider_cache = {}
        logger.debug("Cleared AI provider cache")


async def get_cached_provider_names() -> List[str]:
    """Return list of provider names currently cached."""
    async with _cache_lock:
        return list(_provider_cache.keys())
