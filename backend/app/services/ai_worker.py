"""
AI orchestration worker: generate AI response, search products and persist message.
"""

import asyncio
import json
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional
from uuid import uuid4

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.ai_response import AIResponse
from app.schemas.chat import ChatMessageCreate, ProductCard
from app.schemas.prompt import PromptFile
from app.services.ai_parser import parse_product_cards
from app.services.ai_providers import ProviderResponse
from app.services.ai_service import AIService
from app.services.ai_service import ai_service as default_ai_service
from app.services.chat import chat_service as default_chat_service
from app.services.product_service import ProductService
from app.services.product_service import (
    product_service as default_product_service,
)
from app.services.utils.last_user_content import (
    _is_system_generated_user_message,
    get_last_user_content,
)
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)


def _normalize_full_response(full_response: Any) -> tuple:
    """Normalize various forms of AI response into canonical pieces.

    Returns (text, products_query, navigation_info, product_cards_list).
    """
    ai_text_response = None
    products_query = None
    navigation_info = None
    product_cards: List[ProductCard] = []

    if isinstance(full_response, AIResponse):
        ai_text_response = full_response.text
        products_query = full_response.products_query
        navigation_info = full_response.navigation
        if full_response.product_cards:
            product_cards = full_response.product_cards
    elif isinstance(full_response, dict):
        ai_text_response = full_response.get("text")
        products_query = full_response.get("products_query")
        navigation_info = full_response.get("navigation")
        raw_cards = full_response.get("product_cards")
        product_cards = parse_product_cards(raw_cards)
    elif isinstance(full_response, str):
        ai_text_response = full_response
    elif isinstance(full_response, ProviderResponse):
        ai_text_response = full_response.content
        # try to parse navigation/product info from raw if possible
        try:
            raw = full_response.raw
            raw_content = raw.choices[0].message.content
            parsed = json.loads(raw_content)
            products_query = parsed.get("products_query")
            navigation_info = parsed.get("navigation")
            raw_cards = parsed.get("product_cards")
            product_cards = parse_product_cards(raw_cards)
        except Exception:
            # best-effort fallback: leave extracted values as-is
            pass

    return ai_text_response, products_query, navigation_info, product_cards


class AIRequestHandler:
    """Handle different AI-request types (search, navigate, text) as methods."""

    def __init__(
        self,
        ai_service: AIService,
        product_service: ProductService,
        prompts: PromptFile,
        messages_for_ai: List[Dict[str, Any]],
        session_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ):
        self.ai_service = ai_service
        self.product_service = product_service
        self.prompts = prompts
        self.messages_for_ai = messages_for_ai
        self.session_id = session_id
        self.correlation_id = correlation_id
        self.db = db

    async def handle_search_products(
        self, slots: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Normalize slots into products_query and return prepared full_response."""
        logger.info(
            "Handler invoked",
            extra={
                "handler": "handle_search_products",
                "session_id": self.session_id,
                "correlation_id": self.correlation_id,
            },
        )

        products_query: Dict[str, Any] = {}
        products_query["keywords"] = (
            slots.get("keywords") if slots.get("keywords") else None
        )
        # Propagate short item name extracted by classifier if present
        if slots.get("item_name"):
            products_query["item_name"] = slots.get("item_name")
        if slots.get("color"):
            products_query["color"] = slots.get("color")
        if slots.get("price_min") is not None:
            products_query["price_min"] = slots.get("price_min")
        if slots.get("price_max") is not None:
            products_query["price_max"] = slots.get("price_max")
        if slots.get("limit") is not None:
            products_query["limit"] = slots.get("limit")

        result = {
            "text": "Ниже представлен результат поиска.",
            "products_query": products_query,
            "navigation": None,
            "product_cards": None,
        }

        logger.info(
            "Handler completed",
            extra={
                "handler": "handle_search_products",
                "session_id": self.session_id,
                "correlation_id": self.correlation_id,
                "products_query": products_query,
            },
        )

        return result

    async def handle_navigate(self, slots: Dict[str, Any]) -> Dict[str, Any]:
        """Attempt to resolve navigation using site_map and AI, fall back to slots."""

        from app.services.site_data.site_map_loader import get_site_map

        logger.info(
            "Handler invoked",
            extra={
                "handler": "handle_navigate",
                "session_id": self.session_id,
                "correlation_id": self.correlation_id,
            },
        )
        site_map = await get_site_map()
        full_response = None

        if site_map:
            nav_prompt_content = (
                "Доступные разделы сайта (site_map):\n\n"
                f"{json.dumps(site_map, ensure_ascii=False, indent=2)}"
                "\n\n\n"
                f"{self.prompts.nav_prompt.content}"
            )

            last_user_content = await get_last_user_content(
                self.messages_for_ai,
                session_id=self.session_id,
                db=self.db,
            )

            augmented_messages = [
                {"role": "user", "content": last_user_content},
                {"role": "user", "content": nav_prompt_content},
            ]
            try:
                nav_resp = await self.ai_service.generate_response(
                    augmented_messages,
                    self.prompts.base_prompt,
                    session_id=self.session_id,
                    correlation_id=self.correlation_id,
                )
            except Exception:
                logger.exception(
                    "Navigation generation failed, falling back to slots"
                )
                nav_resp = None

            if nav_resp:
                # Normalize response and prefer LLM-provided text when available
                ai_text, _, nav_from_ai, _ = _normalize_full_response(nav_resp)
                nav = nav_from_ai
                if not nav and isinstance(nav_resp, dict):
                    nav = nav_resp.get("navigation") or nav_resp

                if isinstance(nav, dict) and (
                    nav.get("url") or nav.get("name")
                ):
                    ### ToDo: analyze the necessity of adding the "text" field with a short answer from the model
                    full_response = {
                        "text": ai_text
                        or f"Ниже представлена ссылка на раздел сайта.",
                        "products_query": None,
                        "navigation": {
                            "name": nav.get("name"),
                            "url": nav.get("url"),
                        },
                        "product_cards": None,
                    }

        if not full_response:
            # Fallback: ask LLM to produce a short clarification question
            # Try to reuse the last user message as context for clarification
            last_user_content = await get_last_user_content(
                self.messages_for_ai,
                session_id=self.session_id,
                db=self.db,
            )

            try:
                user_context = last_user_content or (
                    "Возможно, пользователь хочет перейти в раздел сайта, но не уточнил, в какой."
                )

                clarify_msgs = [
                    {
                        "role": "system",
                        "content": self.prompts.clarify_prompt.content,
                    },
                    {"role": "user", "content": user_context},
                ]

                clar_resp = await self.ai_service.generate_response(
                    clarify_msgs,
                    self.prompts.clarify_prompt,
                    session_id=self.session_id,
                    correlation_id=self.correlation_id,
                )

                ai_text, _, _, _ = _normalize_full_response(clar_resp)
                if not ai_text or not ai_text.strip():
                    raise ValueError("empty clarification from model")

                text = ai_text.strip()

            except Exception:
                logger.exception(
                    "Clarification generation failed, using simple fallback"
                )
                text = "Куда Вы хотите перейти? Уточните, пожалуйста: каталог, контакты или другой раздел сайта."

            full_response = {
                "text": text,
                "products_query": None,
                "navigation": None,
                "product_cards": None,
            }

        logger.info(
            "Handler completed",
            extra={
                "handler": "handle_navigate",
                "session_id": self.session_id,
                "correlation_id": self.correlation_id,
                "navigation": (
                    full_response.get("navigation") if full_response else None
                ),
            },
        )
        return full_response

    async def handle_text(self) -> Any:
        """Ask main generator to produce final answer (text)."""
        logger.info(
            "Handler invoked",
            extra={
                "handler": "handle_text",
                "session_id": self.session_id,
                "correlation_id": self.correlation_id,
            },
        )
        last_user_content = await get_last_user_content(
            self.messages_for_ai,
            session_id=self.session_id,
            db=self.db,
        )
        prepared_messages: List[Dict[str, Any]] = [
            {"role": "system", "content": self.prompts.base_prompt.content}
        ]
        last_user_index: Optional[int] = None
        for message in self.messages_for_ai:
            if not isinstance(message, dict):
                continue
            content = message.get("content")
            if not content:
                continue
            if (
                message.get("role") == "user"
                or message.get("message_type") == "user"
            ) and _is_system_generated_user_message(message):
                continue
            role = message.get("role")
            if not role:
                msg_type = (message.get("message_type") or "").lower()
                if msg_type == "assistant":
                    role = "assistant"
                elif msg_type == "system":
                    role = "system"
                else:
                    role = "user"
            prepared_messages.append({"role": role, "content": content})
            if role == "user":
                last_user_index = len(prepared_messages) - 1
        if last_user_content:
            if last_user_index is not None:
                prepared_messages[last_user_index][
                    "content"
                ] = last_user_content
            else:
                prepared_messages.append(
                    {"role": "user", "content": last_user_content}
                )
        resp = await self.ai_service.generate_response(
            prepared_messages,
            self.prompts.base_prompt,
            session_id=self.session_id,
            correlation_id=self.correlation_id,
        )
        logger.info(
            "Handler completed",
            extra={
                "handler": "handle_text",
                "session_id": self.session_id,
                "correlation_id": self.correlation_id,
                "text_snippet": (
                    (resp.text if isinstance(resp, AIResponse) else str(resp))[
                        :200
                    ]
                    if resp
                    else None
                ),
            },
        )
        return resp

    async def handle_list_sections(self) -> Dict[str, Any]:
        """Return a nicely formatted textual list of site sections based on site_map.

        The method uses the cached `site_map` loader and builds a readable
        response text that preserves hierarchy. No LLM call is required to
        produce the list itself; the LLM may be used downstream only for
        polishing (not used here to keep result deterministic).
        """
        from app.services.site_data.site_map_loader import get_site_map

        site_map = await get_site_map()
        logger.info(
            "Handler invoked",
            extra={
                "handler": "handle_list_sections",
                "session_id": self.session_id,
                "correlation_id": self.correlation_id,
            },
        )

        def _flatten_and_format(items, level=0):
            lines = []
            prefix = "  " * level + "- "
            if not items:
                return lines
            for it in items:
                name = it.get("name") or ""
                url = it.get("url") or ""
                line = f"{prefix}{name} ({url})" if url else f"{prefix}{name}"
                lines.append(line)
                children = it.get("children")
                if children:
                    lines.extend(_flatten_and_format(children, level + 1))
            return lines

        text = ""
        navigation_payload = None

        if site_map:
            # site_map may be either list or dict root
            if isinstance(site_map, dict):
                root = [site_map]
            else:
                root = site_map

            # Limit number of nodes sent to LLM and returned in-text to avoid huge dumps
            MAX_NODES = 10
            root_trimmed = root if len(root) <= MAX_NODES else root[:MAX_NODES]

            # Build concise top-level summary (safe fallback)
            try:
                top_lines = [
                    (
                        f"- {i.get('name')} ({i.get('url')})"
                        if i.get("url")
                        else f"- {i.get('name')}"
                    )
                    for i in root_trimmed
                ]
            except Exception:
                top_lines = []

            text = "Вот основные разделы сайта:\n" + "\n".join(top_lines)

            # For frontend/navigation metadata, expose top-level items only (trimmed)
            try:
                navigation_payload = [
                    {"name": i.get("name"), "url": i.get("url")}
                    for i in root_trimmed
                ]
            except Exception:
                navigation_payload = None

            # Polishing step: ask LLM to produce a nicer text based on user query
            last_user_content = await get_last_user_content(
                self.messages_for_ai,
                session_id=self.session_id,
                db=self.db,
            )
            polish_input = [
                {
                    "role": "system",
                    "content": self.prompts.site_map_prompt.content,
                },
                {"role": "user", "content": last_user_content},
                {
                    "role": "user",
                    "content": "SITE_MAP:\n"
                    + json.dumps(root_trimmed, ensure_ascii=False, indent=2),
                },
            ]

            try:
                polished = await self.ai_service.generate_response(
                    polish_input,
                    self.prompts.site_map_prompt,
                    session_id=self.session_id,
                    correlation_id=self.correlation_id,
                )
                # If LLM returned ProviderResponse-like dict or AIResponse, normalize
                if isinstance(polished, dict) and polished.get("text"):
                    text = polished.get("text")
                elif isinstance(polished, AIResponse):
                    text = polished.text
                elif isinstance(polished, str) and polished.strip():
                    text = polished
            except Exception:
                logger.exception("Polishing site_map text with LLM failed")

        else:
            text = "Карта сайта недоступна."

        logger.info(
            "Handler completed",
            extra={
                "handler": "handle_list_sections",
                "session_id": self.session_id,
                "correlation_id": self.correlation_id,
                "navigation_count": (
                    len(navigation_payload) if navigation_payload else 0
                ),
            },
        )
        return {
            "text": text,
            "products_query": None,
            "navigation": navigation_payload,
            "product_cards": None,
        }

    async def suggest_sections_for_query(
        self,
        products_query: Any,
        mysql_db_provider: Optional[Callable[[], AsyncGenerator]],
        max_sections: int = 5,
    ) -> Dict[str, Any]:
        """Suggest site sections relevant to a product search query.

        Returns a dict shaped like handle_list_sections output but focused on
        the categories most related to the given keywords. The text includes
        a polite message that there were no products and suggests sections.
        """
        from collections import Counter

        from app.services.site_data.site_map_loader import get_site_map

        logger.info(
            "Handler invoked",
            extra={
                "handler": "suggest_sections_for_query",
                "session_id": self.session_id,
                "correlation_id": self.correlation_id,
                "products_query": products_query,
            },
        )

        # Resolve keywords string
        keywords = None
        if isinstance(products_query, dict):
            keywords = products_query.get("keywords")
        elif isinstance(products_query, str):
            keywords = products_query

        # Default fallback: return full list_sections if no keywords available
        if not keywords or not mysql_db_provider:
            return await self.handle_list_sections()

        # Aggregate category counts from DB using relaxed search to increase recall
        category_counter: Counter = Counter()
        try:
            async for mysql_db in mysql_db_provider():
                # Use repository-level search with relaxed fallback to find candidate rows
                rows = await self.product_service.search_products(
                    mysql_db,
                    {"keywords": keywords},  # passes through to repository
                )
                for r in rows:
                    # Support both mapping rows and ProductCard models
                    if isinstance(r, dict):
                        cat = r.get("category") or ""
                    elif hasattr(r, "category"):
                        cat = getattr(r, "category") or ""
                    else:
                        cat = ""
                    if cat:
                        category_counter[cat.strip()] += 1
                break
        except Exception:
            # On any DB error, fall back to full site map listing
            return await self.handle_list_sections()

        if not category_counter:
            # No categories found -> return generic site map suggestion
            return await self.handle_list_sections()

        # Pick top categories
        top_categories = [
            c for c, _ in category_counter.most_common(max_sections)
        ]

        # Map categories to site_map nodes (try to find exact or substring matches)
        site_map = await get_site_map()

        def _flatten_nodes(items):
            for it in items:
                yield it
                for child in it.get("children", []) or []:
                    yield from _flatten_nodes([child])

        nodes = []
        if site_map:
            root = site_map if isinstance(site_map, list) else [site_map]
            for node in _flatten_nodes(root):
                name = (node.get("name") or "").strip()
                url = node.get("url")
                if name:
                    nodes.append({"name": name, "url": url})

        navigation_payload = []
        for cat in top_categories:
            matched = None
            cat_l = cat.lower()
            for n in nodes:
                n_l = n["name"].lower()
                if n_l == cat_l or cat_l in n_l or n_l in cat_l:
                    matched = n
                    break
            if matched:
                navigation_payload.append(matched)
            else:
                # If no exact node, suggest the top-level catalog page as fallback
                navigation_payload.append({"name": cat, "url": "/catalog"})

        # Build deterministic text message (no LLM polishing here)
        lines = []
        for n in navigation_payload:
            if n.get("url"):
                lines.append(f"- [{n.get('name')}]({n.get('url')})")
            else:
                lines.append(f"- {n.get('name')}")

        # Exact phrase required by task
        header = (
            "К сожалению, по Вашему запросу, товаров не найдено, но, возможно, "
            "Вам будут интересны следующие разделы сайта:\n"
        )
        text = header + "\n".join(lines)

        logger.info(
            "Handler completed",
            extra={
                "handler": "suggest_sections_for_query",
                "session_id": self.session_id,
                "correlation_id": self.correlation_id,
                "navigation_count": (
                    len(navigation_payload) if navigation_payload else 0
                ),
            },
        )
        return {
            "text": text,
            "products_query": None,
            "navigation": navigation_payload,
            "product_cards": None,
        }

    async def perform_product_search(
        self,
        products_query: Any,
        mysql_db_provider: Optional[Callable[[], AsyncGenerator]],
    ) -> List[ProductCard]:
        """Run product search using provided mysql_db_provider and product_service."""

        logger.info(
            "Handler invoked",
            extra={
                "handler": "perform_product_search",
                "session_id": self.session_id,
                "correlation_id": self.correlation_id,
                "products_query": products_query,
            },
        )

        product_cards: List[ProductCard] = []
        if not products_query or not mysql_db_provider:
            logger.info(
                "Handler completed (early exit)",
                extra={
                    "handler": "perform_product_search",
                    "session_id": self.session_id,
                    "correlation_id": self.correlation_id,
                    "found": 0,
                },
            )
            return product_cards

        try:
            if hasattr(products_query, "model_dump"):
                products_query = products_query.model_dump()

            logger.info(
                "Performing product search",
                extra={"products_query": products_query},
            )

            async for mysql_db in mysql_db_provider():
                logger.debug(
                    "Calling product_service.search_products",
                    extra={"query": products_query},
                )
                product_cards = await self.product_service.search_products(
                    mysql_db, products_query
                )
                if not product_cards:
                    fallback_keywords = None
                    if isinstance(products_query, dict):
                        fallback_keywords = products_query.get("keywords")
                    elif isinstance(products_query, str):
                        fallback_keywords = products_query

                    if fallback_keywords:
                        logger.info(
                            "No products found, trying fallback keyword search",
                            extra={"keywords": fallback_keywords},
                        )
                        fallback_params = {
                            "keywords": fallback_keywords,
                            "limit": (
                                products_query.get("limit")
                                if isinstance(products_query, dict)
                                else None
                            ),
                        }
                        # Preserve color filter in fallback if originally requested
                        if (
                            isinstance(products_query, dict)
                            and products_query.get("color") is not None
                        ):
                            fallback_params["color"] = products_query.get(
                                "color"
                            )
                        product_cards = (
                            await self.product_service.search_products(
                                mysql_db, fallback_params
                            )
                        )
                break
        except Exception as exc:
            logger.exception(
                "Product search failed, continuing without products",
                extra={"error": str(exc)},
            )
            product_cards = []
        logger.info(
            "Handler completed",
            extra={
                "handler": "perform_product_search",
                "session_id": self.session_id,
                "correlation_id": self.correlation_id,
                "found": len(product_cards) if product_cards else 0,
            },
        )
        return product_cards


async def generate_and_persist_ai(
    db: AsyncSession,
    session_id: str,
    messages_for_ai: List[Dict[str, Any]],
    prompts: PromptFile,
    mysql_db_provider: Optional[Callable[[], AsyncGenerator]] = None,
    ai_service=default_ai_service,
    product_service=default_product_service,
    chat_service=default_chat_service,
    correlation_id: Optional[str] = None,
) -> AIResponse:
    """Generate AI response, search products if requested, persist assistant message and return AIResponse.

    Services are injectable for easier testing and to follow Dependency Inversion.
    """

    # ensure correlation id exists for tracing this orchestration (use provided if any)
    if not correlation_id:
        correlation_id = str(uuid4())
    logger.info(
        "Handler invoked",
        extra={
            "handler": "generate_and_persist_ai",
            "session_id": session_id,
            "correlation_id": correlation_id,
        },
    )

    # Step 1: classify user intent with lightweight classifier
    classifier_result = await ai_service.classify_query(
        messages_for_ai,
        prompts.class_prompt,
        session_id=session_id,
        correlation_id=correlation_id,
        db=db,
    )

    # Pydantic model live import to validate classifier result
    from app.schemas.ai_response import ClassifierResponse
    from pydantic import ValidationError as PydanticValidationError

    try:
        class_res = ClassifierResponse(**classifier_result)
        # Log classifier result for observability
        try:
            logger.info(
                "Classifier result",
                extra={
                    "classifier_result": (
                        class_res.model_dump()
                        if hasattr(class_res, "model_dump")
                        else class_res.dict()
                    )
                },
            )
        except Exception:
            # best-effort logging, do not fail flow
            logger.info(
                "Classifier result (fallback)",
                extra={"raw": classifier_result},
            )
    except PydanticValidationError:
        # If classification failed to produce expected schema, fall back to direct generation
        logger.warning(
            "Classifier produced invalid schema, falling back to single-step generation",
            extra={"raw": classifier_result},
        )
        full_response = await ai_service.generate_response(
            messages_for_ai,
            prompts.base_prompt,
            session_id=session_id,
            correlation_id=correlation_id,
        )
        # support AIResponse instances or dicts
        _resp_text, _, _, _ = _normalize_full_response(full_response)
        if not _resp_text:
            raise RuntimeError(
                "AI response generation failed or returned no text"
            )
        # proceed with existing single-step flow
        classifier_result = None
        class_res = None

    # If classifier_result is valid, decide which handler to run.
    full_response = None
    handler = AIRequestHandler(
        ai_service,
        product_service,
        prompts,
        messages_for_ai,
        session_id=session_id,
        correlation_id=correlation_id,
        db=db,
    )

    # classifier threshold configurable via settings.ai.classifier_threshold (fallback 0.8)
    try:
        threshold = getattr(
            getattr(settings, "ai", None), "classifier_threshold", 0.8
        )
    except Exception:
        threshold = 0.8

    if class_res:
        intent = class_res.intent
        slots = class_res.slots or {}
        confidence = class_res.confidence or 0.0

        # Always allow explicit request for listing sections regardless of confidence
        if intent == "list_sections":
            logger.info(
                "Classifier decision: forcing list_sections despite confidence",
                extra={
                    "intent": intent,
                    "confidence": confidence,
                    "threshold": threshold,
                },
            )
            full_response = await handler.handle_list_sections()

        # High-confidence branch: trust classifier
        elif confidence >= threshold:
            logger.info(
                "Classifier decision: high confidence - routing to handler",
                extra={
                    "intent": intent,
                    "confidence": confidence,
                    "threshold": threshold,
                },
            )
            if intent == "search_products":
                full_response = await handler.handle_search_products(slots)
            elif intent == "navigate":
                full_response = await handler.handle_navigate(slots)
            else:
                full_response = await handler.handle_text()

        # Low-confidence branch: route user to list_sections for safe, deterministic guidance
        else:
            logger.info(
                "Classifier low confidence - routing to list_sections handler",
                extra={
                    "intent": intent,
                    "confidence": confidence,
                    "threshold": threshold,
                },
            )
            try:
                full_response = await handler.handle_list_sections()
            except Exception:
                logger.exception(
                    "list_sections handler failed under low-confidence fallback, falling back to text handler"
                )
                full_response = await handler.handle_text()
    else:
        # No classifier result — fall back to full generation
        full_response = await handler.handle_text()

    # Normalize and validate AI response using helper
    ai_text_response, products_query, navigation_info, product_cards = (
        _normalize_full_response(full_response)
    )

    # Log model answer for observability
    try:
        # Try to resolve provider model name from ai_service if available
        model_name = None
        try:
            provider_obj = getattr(ai_service, "provider", None)
            if provider_obj:
                model_name = getattr(provider_obj, "model", None)
        except Exception:
            model_name = None
        if not model_name:
            model_name = getattr(settings, "ai", None) and getattr(
                settings.ai, "provider", None
            )

        logger.info(
            "Model answer generated",
            extra={
                "text_snippet": (ai_text_response or "")[:400],
                "products_query": products_query,
                "navigation_info": navigation_info,
                "model": model_name,
                "correlation_id": correlation_id,
            },
        )

        # Debug: include fuller text (truncated) with model name for deeper inspection
        try:
            logger.debug(
                "Model full answer (debug)",
                extra={
                    "text": (ai_text_response or "")[:2000],
                    "model": model_name,
                },
            )
        except Exception:
            # Do not let debug logging affect main flow
            pass
    except Exception:
        # avoid breaking the flow if logging fails
        logger.info("Model answer generated (fallback)")

    if not ai_text_response:
        raise RuntimeError("AI response generation failed or returned no text")

    # Optionally perform product search using provided mysql_db_provider
    if products_query and mysql_db_provider:
        product_cards = await handler.perform_product_search(
            products_query, mysql_db_provider
        )

    # If a product query was requested but no products were found,
    # try to generate section suggestions (prefer deterministic helper).
    if products_query and not product_cards:
        try:
            suggestion = await handler.suggest_sections_for_query(
                products_query, mysql_db_provider
            )
            ai_text_response = suggestion.get("text") or ai_text_response
            # override navigation_info so frontend can use suggestions
            navigation_info = suggestion.get("navigation") or navigation_info
        except Exception:
            # Preserve old graceful fallback if suggestion generation fails
            ai_text_response = "К сожалению, по Вашему запросу ничего не найдено.\nПопробуйте переформулировать запрос."

    message_metadata = {"generated_by": settings.ai.provider}
    # attach correlation id for tracing
    message_metadata["correlation_id"] = correlation_id
    if products_query:
        message_metadata["products_query"] = products_query
    # If navigation_info is a list (list_sections), include it in metadata
    # but ensure AIResponse.navigation remains a dict or None to satisfy schema.
    nav_for_airesponse = None
    if navigation_info:
        if isinstance(navigation_info, list):
            message_metadata["navigation_info"] = navigation_info
            nav_for_airesponse = None
        else:
            message_metadata["navigation_info"] = navigation_info
            nav_for_airesponse = navigation_info
    if product_cards:
        message_metadata["product_cards"] = [
            card.model_dump() for card in product_cards
        ]

    ai_message = ChatMessageCreate(
        message_type="assistant",
        content=ai_text_response,
        message_metadata=message_metadata,
        correlation_id=correlation_id,
    )

    # Persist message in DB
    await chat_service.add_message(db, session_id, ai_message)

    # Build and return AIResponse model instance
    ai_response = AIResponse(
        text=ai_text_response,
        products_query=products_query,
        navigation=nav_for_airesponse,
        product_cards=product_cards if product_cards else None,
    )
    logger.info(
        "Handler completed",
        extra={
            "handler": "generate_and_persist_ai",
            "session_id": session_id,
            "correlation_id": correlation_id,
            "text_snippet": (ai_text_response or "")[:300],
            "products_found": len(product_cards) if product_cards else 0,
        },
    )
    return ai_response
