"""
AI service implementation using OpenAI client with support for YandexGPT and Ollama
"""

import json
import re
from typing import Any, Dict, List

from pydantic import ValidationError

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.ai_response import AIResponse
from app.schemas.prompt import Prompt
from app.services.ai_providers import BaseAIProvider, get_provider

logger = get_logger(__name__)

TEMPERATURE = 0.2
MAX_TOKENS = 1000


def _extract_json_from_text(text: str) -> str | None:
    """Extract first JSON object from text if present"""
    # Simple regex to find {...} block - non-greedy
    m = re.search(r"\{[\s\S]*\}\s*$", text)
    if m:
        return m.group(0)
    # fallback: try to find first balanced braces block
    m = re.search(r"\{", text)
    if not m:
        return None
    start = m.start()
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return None


class AIService:
    """Service for interacting with AI providers using provider factory."""

    def __init__(self):
        """Initialize AI service with provider instance."""
        self.provider_name = settings.ai.provider
        self.provider: BaseAIProvider = get_provider(self.provider_name)

    async def generate_response(
        self, messages: List[Dict[str, Any]], prompt: Prompt
    ) -> Dict[str, Any]:
        """Generate AI response using the configured provider."""
        try:
            return await self._generate_openai_response(messages, prompt)
        except Exception as e:
            logger.exception(f"Unexpected error in {self.provider_name}: {e}")
            raise

    async def classify_query(
        self, messages: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Run a lightweight classification of the user's intent and extract slots.

        Returns a dict matching `ClassifierResponse` schema.
        """
        # Build a classification prompt that returns canonical intents and examples
        system_prompt = (
            "Классифицируй намерение пользователя и извлеки слоты. "
            'Верни ОДИН из канонических intents: "navigate", "search_products", "text_only". '
            'Верни только валидный JSON с полями: {"intent":..., "slots":..., "confidence":...}. '
            "Примеры:\n"
            'User: "Покажи мне мужские футболки"\n'
            '-> {"intent":"search_products","slots":{"keywords":"мужские футболки","limit":null},"confidence":0.95}\n'
            'User: "Перейди в каталог товаров"\n'
            '-> {"intent":"navigate","slots":{"name":"Каталог","url":"/catalog"},"confidence":0.9}\n'
            'User: "Перечисли все разделы сайта"\n'
            '-> {"intent":"navigate","slots":{},"confidence":0.95}\n'
            'User: "Здравствуйте"\n'
            '-> {"intent":"text_only","slots":{},"confidence":0.99}\n'
            "Дополнение: распознавай вопросы о списке разделов сайта (например: 'перечисли разделы', 'какие разделы сайта', 'покажи разделы сайта') и в этом случае выставляй intent=\"navigate\" с пустыми slots и высокой confidence.\n"
            "Инструкция: если модель не уверена — верни низкое значение confidence. Поле slots может быть пустым объектом {} или null."
        )

        openai_messages = [{"role": "system", "content": system_prompt}]
        # Use only the last user message for classification to reduce tokens
        if messages:
            last = messages[-1]
            role = (
                "user" if last.get("message_type") == "user" else "assistant"
            )
            openai_messages.append(
                {"role": role, "content": last.get("content")}
            )

        try:
            response = await self.provider.create_completion(
                openai_messages, temperature=0.0, max_tokens=200
            )
        except Exception:
            logger.exception("AI provider classification failed")
            raise

        try:
            raw_content = response.choices[0].message.content
        except Exception:
            raw_content = ""

        logger.info(
            "AI classification received", extra={"snippet": raw_content[:200]}
        )

        # Try parse JSON
        try:
            parsed = json.loads(raw_content)
        except json.JSONDecodeError:
            json_block = _extract_json_from_text(raw_content)
            if json_block:
                try:
                    parsed = json.loads(json_block)
                except json.JSONDecodeError:
                    parsed = {
                        "intent": "unknown",
                        "slots": None,
                        "confidence": 0.0,
                        "raw": {"text": raw_content},
                    }
            else:
                parsed = {
                    "intent": "unknown",
                    "slots": None,
                    "confidence": 0.0,
                    "raw": {"text": raw_content},
                }

        # Normalize output
        parsed.setdefault("intent", "unknown")
        parsed.setdefault("slots", None)
        parsed.setdefault("confidence", 0.0)
        parsed.setdefault("raw", {"text": raw_content})

        return parsed

    async def _generate_openai_response(
        self, messages: List[Dict[str, Any]], prompt: Prompt
    ) -> Dict[str, Any]:
        """Generate response using AI provider"""
        # Support two input formats for `messages`:
        # - preformatted OpenAI-style messages: dicts with 'role' and 'content'
        # - internal DB messages: dicts with 'message_type' and 'content'
        if (
            messages
            and isinstance(messages[0], dict)
            and "role" in messages[0]
        ):
            # assume caller provided full OpenAI message list (do not prepend system prompt)
            openai_messages = messages
        else:
            # Convert DB messages to OpenAI format and prepend system prompt
            openai_messages = [{"role": "system", "content": prompt.content}]
            for msg in messages:
                role = (
                    "user"
                    if msg.get("message_type") == "user"
                    else "assistant"
                )
                openai_messages.append(
                    {"role": role, "content": msg.get("content")}
                )

        # Perform the API request via provider
        try:
            response = await self.provider.create_completion(
                openai_messages, temperature=TEMPERATURE, max_tokens=MAX_TOKENS
            )
        except Exception:
            logger.exception("AI provider request failed")
            raise

        # log safe snippet of response
        try:
            raw_content = response.choices[0].message.content
        except Exception:
            raw_content = ""
        logger.info(
            "AI response received", extra={"snippet": raw_content[:200]}
        )

        if response.choices and response.choices[0].message:
            response_content = response.choices[0].message.content

            # Try to parse direct JSON first
            try:
                parsed = json.loads(response_content)
            except json.JSONDecodeError:
                # Try to extract JSON block from mixed text
                json_block = _extract_json_from_text(response_content)
                if json_block:
                    try:
                        parsed = json.loads(json_block)
                    except json.JSONDecodeError:
                        parsed = {"text": response_content}
                else:
                    parsed = {"text": response_content}

            # If parsed is a navigation object (e.g. {"name":..., "url":...})
            # return it directly to allow callers (worker) to handle it without
            # raising a Pydantic validation warning about missing `text`.
            if isinstance(parsed, dict) and (
                ("name" in parsed and "url" in parsed)
                or (
                    "navigation" in parsed
                    and isinstance(parsed.get("navigation"), dict)
                )
            ):
                return parsed

            # Validate with Pydantic model if possible
            try:
                ai_resp = AIResponse(**parsed)
                return ai_resp.model_dump()
            except ValidationError as ve:
                logger.warning(
                    "AI response validation failed", extra={"errors": str(ve)}
                )
                # Return best-effort dict ensuring keys exist
                if isinstance(parsed, dict) and parsed.get("text"):
                    # Guarantee optional fields are present
                    parsed.setdefault("products_query", None)
                    parsed.setdefault("navigation", None)
                    parsed.setdefault("product_cards", None)
                    return parsed
                return {
                    "text": response_content,
                    "products_query": None,
                    "navigation": None,
                    "product_cards": None,
                }

        # Fallback
        return {
            "text": "Sorry, AI could not generate a response.",
            "products_query": None,
            "navigation": None,
            "product_cards": None,
        }


# Singleton instance
ai_service = AIService()
