"""
AI service implementation using OpenAI client with support for YandexGPT
"""

from typing import Any, Dict, List

import httpx

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

TEMPERATURE = 0.2
MAX_TOKENS = 1000


class AIService:
    """Service for interacting with AI providers (OpenAI, YandexGPT, Ollama)"""

    def __init__(self):
        """Initialize AI service with appropriate client"""
        self.provider = settings.ai.provider

        # Validate provider-specific settings
        if self.provider == "yandex":
            if (
                not settings.yandexai.api_key
                or not settings.yandexai.folder_id
            ):
                logger.error("YandexGPT API credentials not configured")

    async def generate_response(self, messages: List[Dict[str, Any]]) -> str:
        """
        Generate AI response using the configured provider.

        Args:
            messages: list of dicts from DB

        Returns:
            str: AI response
        """
        try:
            if self.provider == "yandex":
                return await self._generate_yandex_response(messages)
        except Exception as e:
            logger.error(f"Unexpected error in {self.provider}: {e}")
            return f"Sorry, an unexpected error occurred: {str(e)}"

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
