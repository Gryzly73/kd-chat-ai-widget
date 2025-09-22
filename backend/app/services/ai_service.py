"""
AI service implementation using OpenAI client with support for YandexGPT and Ollama
"""

import asyncio
import json
from typing import Any, Dict, List

import httpx
from openai import AsyncOpenAI

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

TEMPERATURE = 0.2
MAX_TOKENS = 1000


def get_ai_client() -> AsyncOpenAI:
    """Initialize AI client based on provider settings"""
    if settings.ai.provider == "yandex":
        return AsyncOpenAI(
            base_url="https://llm.api.cloud.yandex.net/v1",
            api_key=settings.yandexai.api_key,
        )
    elif settings.ai.provider == "ollama":
        return AsyncOpenAI(
            base_url=f"{settings.ollama.url}/v1",
            api_key="ollama",  # Ollama doesn't require real API key
        )
    # elif settings.ai.provider == "openai":
    #     return AsyncOpenAI(api_key=settings.openai.api_key)
    else:
        raise ValueError(f"Unsupported AI provider: {settings.ai.provider}")


def get_ai_model() -> str:
    if settings.ai.provider == "yandex":
        return (
            f"gpt://{settings.yandexai.folder_id}/"
            f"{settings.yandexai.model}/latest"
        )
    elif settings.ai.provider == "ollama":
        return settings.ollama.model
    # elif settings.ai.provider == "yandex":
    #     return settings.openai.model
    else:
        raise ValueError(f"Unsupported AI provider: {settings.ai.provider}")


class AIService:
    """Service for interacting with AI providers (OpenAI, YandexGPT, Ollama)"""

    def __init__(self):
        """Initialize AI service with appropriate client"""
        self.provider = settings.ai.provider
        self.client = get_ai_client()

        # Validate provider-specific settings
        if self.provider == "yandex":
            if (
                not settings.yandexai.api_key
                or not settings.yandexai.folder_id
            ):
                logger.error("YandexGPT API credentials not configured")
        elif self.provider == "openai":
            if not settings.openai.api_key:
                logger.error("OpenAI API key not configured")
        elif self.provider == "ollama":
            if not settings.ollama.url:
                logger.error("Ollama URL not configured")

    async def generate_response(self, messages: List[Dict[str, Any]]) -> str:
        """
        Generate AI response using the configured provider.

        Args:
            messages: list of dicts from DB

        Returns:
            str: AI response
        """
        try:
            return await self._generate_openai_response(messages)
            # if self.provider == "yandex":
            #     return await self._generate_yandex_response(messages)
            # else:
            #     return await self._generate_openai_response(messages)
        except Exception as e:
            logger.error(f"Unexpected error in {self.provider}: {e}")
            return f"Sorry, an unexpected error occurred: {str(e)}"

    async def _generate_openai_response(
        self, messages: List[Dict[str, Any]]
    ) -> str:
        """Generate response using OpenAI-compatible API (OpenAI, Ollama)"""
        # Convert DB messages to OpenAI format
        openai_messages = [
            {
                "role": "system",
                "content": "You are a helpful AI assistant for an e-commerce site.",
            }
        ]

        for msg in messages:
            role = "user" if msg["message_type"] == "user" else "assistant"
            openai_messages.append({"role": role, "content": msg["content"]})

        # Get model name based on provider
        model_name = get_ai_model()

        response = await self.client.chat.completions.create(
            model=model_name,
            messages=openai_messages,
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
        )

        if response.choices and response.choices[0].message:
            return response.choices[0].message.content

        return "Sorry, AI could not generate a response."

    async def _generate_yandex_response(
        self, messages: List[Dict[str, Any]]
    ) -> str:
        """Generate response using YandexGPT REST API"""
        # Convert DB messages to YandexGPT format
        yandex_messages = [
            {
                "role": "system",
                "text": "You are a helpful AI assistant for an e-commerce site.",
            }
        ]

        for msg in messages:
            role = "user" if msg["message_type"] == "user" else "assistant"
            yandex_messages.append({"role": role, "text": msg["content"]})

        url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        headers = {
            "Authorization": f"Api-Key {settings.yandexai.api_key}",
            "Content-Type": "application/json",
        }

        data = {
            "modelUri": f"gpt://{settings.yandexai.folder_id}/{settings.yandexai.model}",
            "completionOptions": {
                "stream": False,
                "temperature": TEMPERATURE,
                "maxTokens": str(MAX_TOKENS),
            },
            "messages": yandex_messages,
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=data)
            if response.status_code == 200:
                result = response.json()
                if "result" in result and "alternatives" in result["result"]:
                    alternatives = result["result"]["alternatives"]
                    if alternatives and "message" in alternatives[0]:
                        return alternatives[0]["message"]["text"]
            else:
                error_text = response.text
                logger.error(
                    f"YandexGPT API error {response.status_code}: {error_text}"
                )

        return "Sorry, AI could not generate a response."


# Singleton instance
ai_service = AIService()
