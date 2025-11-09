"""
AI provider implementations and factory.
"""

import asyncio
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import aiohttp
from openai import AsyncOpenAI
from pydantic import BaseModel

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class ProviderResponse(BaseModel):
    """Uniform adapter returned by AI providers.

    - content: main text content extracted from the provider response
    - raw: original provider response object for callers that need full access
    """

    content: str
    raw: Any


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
        # YandexGPT использует прямой HTTP API, а не OpenAI-совместимый
        self.api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        self.api_key = settings.yandexai.api_key
        self.folder_id = settings.yandexai.folder_id
        self.model = settings.yandexai.model

    async def create_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> Any:
        """Create completion using YandexGPT direct HTTP API."""
        
        # Преобразуем сообщения в формат YandexGPT
        yandex_messages = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            # YandexGPT использует "system" и "user" роли
            if role == "assistant":
                role = "user"  # YandexGPT не поддерживает assistant в messages
            yandex_messages.append({"role": role, "text": content})
        
        payload = {
            "modelUri": f"gpt://{self.folder_id}/{self.model}/latest",
            "completionOptions": {
                "stream": False,
                "temperature": temperature,
                "maxTokens": max_tokens
            },
            "messages": yandex_messages
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        try:
            timeout = aiohttp.ClientTimeout(total=60.0)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    self.api_url,
                    json=payload,
                    headers=headers
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"YandexGPT API error {response.status}: {error_text}")
                        raise Exception(f"YandexGPT API error {response.status}: {error_text[:200]}")
                    
                    result = await response.json()
                    
                    # Извлекаем текст из ответа YandexGPT
                    try:
                        content = result["result"]["alternatives"][0]["message"]["text"]
                    except (KeyError, IndexError) as e:
                        logger.error(f"Failed to extract content from YandexGPT response: {e}, response: {result}")
                        content = ""
                    
                    return ProviderResponse(content=content, raw=result)
        except asyncio.TimeoutError:
            logger.error("YandexGPT API request timed out after 60 seconds")
            raise Exception("Request timed out: YandexGPT API did not respond in time")
        except Exception as e:
            logger.error(f"YandexGPT API error: {e}")
            raise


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
        return ProviderResponse(content=content, raw=raw)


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
