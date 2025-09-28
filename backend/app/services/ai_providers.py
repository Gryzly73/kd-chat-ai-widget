"""
AI provider implementations and factory.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List

from openai import AsyncOpenAI

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class BaseAIProvider(ABC):
    """Abstract interface for AI provider implementations."""

    @abstractmethod
    async def create_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> Any:
        """Create a completion for the given messages."""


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
        return await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )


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
        return await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )


def get_provider(name: str) -> BaseAIProvider:
    """Factory: return provider instance for given name."""
    if name == "yandex":
        return YandexProvider()
    if name == "ollama":
        return OllamaProvider()
    raise ValueError(f"Unsupported AI provider: {name}")
