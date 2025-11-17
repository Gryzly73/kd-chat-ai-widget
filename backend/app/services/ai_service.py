"""
AI service implementation using OpenAI client with support for YandexGPT and Ollama
"""

import json
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.ai_response import AIResponse
from app.schemas.prompt import Prompt
from app.services.ai_parser import extract_json_from_text, parse_ai_response
from app.services.ai_providers import (
    BaseAIProvider,
    ProviderResponse,
    get_provider,
)
from app.services.utils.last_user_content import get_last_user_content
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)

TEMPERATURE = 0.2
MAX_TOKENS = 1000


class AIService:
    """Service for interacting with AI providers using provider factory."""

    def __init__(self):
        """Initialize AI service; provider is resolved lazily in async context."""
        self.provider_name = settings.ai.provider
        self.provider: Optional[BaseAIProvider] = None

    async def _ensure_provider(self) -> None:
        """Ensure provider instance is available (resolve async factory)."""
        if self.provider is None:
            self.provider = await get_provider(self.provider_name)

    async def generate_response(
        self,
        messages: List[Dict[str, Any]],
        prompt: Prompt,
        session_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
    ) -> AIResponse | Dict[str, Any]:
        """Generate AI response using the configured provider.

        Returns either an `AIResponse` instance or a raw dict (for navigation-like
        objects). Parsing and validation delegated to `ai_parser.parse_ai_response`.
        """
        try:
            raw = await self._generate_openai_response(
                messages,
                prompt,
                session_id=session_id,
                correlation_id=correlation_id,
            )
        except Exception as e:
            logger.exception(
                f"Unexpected error in {self.provider_name}: {e}",
                extra={
                    "session_id": session_id,
                    "correlation_id": correlation_id,
                },
            )
            raise

        # If provider already returned a dict/AIResponse-like dict, try to parse
        if isinstance(raw, dict) and raw.get("text") is None:
            # Possibly a navigation dict — return as-is
            return raw

        # raw may be a dict with text or a raw text string; normalize to string
        response_text = (
            raw
            if isinstance(raw, str)
            else raw.get("text") if isinstance(raw, dict) else str(raw)
        )

        parsed = parse_ai_response(response_text)
        return parsed

    async def classify_query(
        self,
        messages: List[Dict[str, Any]],
        prompt: Prompt,
        session_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Run a lightweight classification of the user's intent and extract slots.

        Returns a dict matching `ClassifierResponse` schema.
        """
        # Build a classification prompt that returns canonical intents and examples

        # Prepare messages: system prompt + only the last user message
        last_user = await get_last_user_content(
            messages, session_id=session_id, db=db
        )

        base_messages = [{"role": "system", "content": prompt.content}]
        if last_user:
            base_messages.append({"role": "user", "content": last_user})

        # Ensemble classification: run 3 independent low-temperature calls and majority-vote
        votes: List[Dict[str, Any]] = []
        raw_snippets: List[str] = []
        try:
            await self._ensure_provider()
            for _ in range(3):
                provider_resp = await self.provider.create_completion(
                    base_messages, temperature=0.0, max_tokens=200
                )
                raw_content = (
                    provider_resp.content
                    if isinstance(provider_resp, ProviderResponse)
                    else ""
                )
                raw_snippets.append(raw_content[:200])

                # Try parse JSON from provider response
                parsed = None
                try:
                    parsed = json.loads(raw_content)
                except json.JSONDecodeError:
                    json_block = extract_json_from_text(raw_content)
                    if json_block:
                        try:
                            parsed = json.loads(json_block)
                        except json.JSONDecodeError:
                            parsed = None

                if not parsed:
                    parsed = {
                        "intent": "unknown",
                        "slots": None,
                        "confidence": 0.0,
                        "raw": {"text": raw_content},
                    }

                # Normalize
                parsed.setdefault("intent", "unknown")
                parsed.setdefault("slots", None)
                parsed.setdefault("confidence", 0.0)
                parsed.setdefault("raw", {"text": raw_content})

                votes.append(parsed)
        except Exception:
            logger.exception(
                "AI provider classification failed",
                extra={
                    "session_id": session_id,
                    "correlation_id": correlation_id,
                },
            )
            raise

        logger.info(
            "AI classification received",
            extra={
                "snippets": raw_snippets,
                "session_id": session_id,
                "correlation_id": correlation_id,
            },
        )

        # Aggregate votes by intent
        intent_counts: Dict[str, int] = {}
        for v in votes:
            intent_counts[v.get("intent")] = (
                intent_counts.get(v.get("intent"), 0) + 1
            )

        # Pick majority intent
        majority_intent = max(intent_counts.items(), key=lambda x: x[1])[0]

        # Choose the vote with majority intent that has highest confidence
        candidates = [v for v in votes if v.get("intent") == majority_intent]
        best = max(candidates, key=lambda x: x.get("confidence") or 0)

        parsed = best

        return parsed

    async def _generate_openai_response(
        self,
        messages: List[Dict[str, Any]],
        prompt: Prompt,
        session_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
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
            await self._ensure_provider()
            # Prepare JSON-serializable provider identifier for logging
            provider_ident = None
            try:
                if self.provider is not None:
                    cls = getattr(self.provider, "__class__", None)
                    if cls is not None:
                        provider_ident = f"{cls.__module__}.{cls.__name__}"
            except Exception:
                provider_ident = None

            logger.debug(
                "Calling AI provider.create_completion",
                extra={
                    "provider": provider_ident,
                    "session_id": session_id,
                    "correlation_id": correlation_id,
                },
            )
            response = await self.provider.create_completion(
                openai_messages, temperature=TEMPERATURE, max_tokens=MAX_TOKENS
            )
        except Exception:
            logger.exception(
                "AI provider request failed",
                extra={
                    "session_id": session_id,
                    "correlation_id": correlation_id,
                },
            )
            raise

        # Provider returns ProviderResponse with extracted `content` and `raw`
        model_name = None
        if isinstance(response, ProviderResponse):
            response_content = response.content
            raw = response.raw
            model_name = getattr(response, "model", None)
        else:
            # backward compatibility: try to treat response as raw object
            raw = response
            try:
                response_content = raw.choices[0].message.content
            except Exception:
                response_content = ""

        # Fallback: prefer response.model, then provider.model, then settings.ai.provider
        if not model_name:
            try:
                model_name = getattr(response, "model", None)
            except Exception:
                model_name = None
        if not model_name:
            try:
                model_name = getattr(self.provider, "model", None)
            except Exception:
                model_name = None
        if not model_name:
            model_name = getattr(settings, "ai", None) and getattr(
                settings.ai, "provider", None
            )

        logger.info(
            "AI response received",
            extra={
                "snippet": (response_content or "")[:200],
                "model": model_name,
                "session_id": session_id,
                "correlation_id": correlation_id,
            },
        )

        if response_content:

            # Try to parse direct JSON first
            try:
                parsed = json.loads(response_content)
            except json.JSONDecodeError:
                # Try to extract JSON block from mixed text
                json_block = extract_json_from_text(response_content)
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
