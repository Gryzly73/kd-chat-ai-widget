"""
AI orchestration worker: generate AI response, search products and persist message.
"""

import asyncio
import json
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional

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
        search_mode: str = "mysql",
    ):
        self.ai_service = ai_service
        self.product_service = product_service
        self.prompts = prompts
        self.messages_for_ai = messages_for_ai
        self.search_mode = search_mode

    async def handle_search_products(
        self, slots: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Normalize slots into products_query and return prepared full_response."""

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

        return {
            "text": "Ниже представлен результат поиска.",
            "products_query": products_query,
            "navigation": None,
            "product_cards": None,
        }

    async def handle_navigate(self, slots: Dict[str, Any]) -> Dict[str, Any]:
        """Attempt to resolve navigation using site_map and AI, fall back to slots."""

        from app.services.site_data.site_map_loader import get_site_map

        site_map = await get_site_map()
        full_response = None

        if site_map:
            nav_prompt_content = (
                "Доступные разделы сайта (site_map):\n\n"
                f"{json.dumps(site_map, ensure_ascii=False, indent=2)}"
                "\n\n\n"
                f"{self.prompts.nav_prompt.content}"
            )

            last_user_content = ""
            if self.messages_for_ai:
                last_msg = self.messages_for_ai[-1]
                if (
                    isinstance(last_msg, dict)
                    and last_msg.get("message_type") == "user"
                ):
                    last_user_content = last_msg.get("content", "")

            augmented_messages = [
                {"role": "user", "content": last_user_content},
                {"role": "user", "content": nav_prompt_content},
            ]
            try:
                nav_resp = await self.ai_service.generate_response(
                    augmented_messages, self.prompts.base_prompt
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
            last_user_content = ""
            if self.messages_for_ai:
                last_msg = self.messages_for_ai[-1]
                if (
                    isinstance(last_msg, dict)
                    and last_msg.get("message_type") == "user"
                ):
                    last_user_content = last_msg.get("content", "")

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
                    clarify_msgs, self.prompts.clarify_prompt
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

        return full_response

    async def handle_text(self) -> Any:
        """Ask main generator to produce final answer (text)."""
        return await self.ai_service.generate_response(
            self.messages_for_ai, self.prompts.base_prompt
        )

    async def handle_list_sections(self) -> Dict[str, Any]:
        """Return a nicely formatted textual list of site sections based on site_map.

        The method uses the cached `site_map` loader and builds a readable
        response text that preserves hierarchy. No LLM call is required to
        produce the list itself; the LLM may be used downstream only for
        polishing (not used here to keep result deterministic).
        """
        from app.services.site_data.site_map_loader import get_site_map

        site_map = await get_site_map()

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
            last_user_content = ""
            if self.messages_for_ai:
                last_msg = self.messages_for_ai[-1]
                if (
                    isinstance(last_msg, dict)
                    and last_msg.get("message_type") == "user"
                ):
                    last_user_content = last_msg.get("content", "")

            # Build messages for polishing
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
                    polish_input, self.prompts.site_map_prompt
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
    ) -> tuple[List[ProductCard], Optional[float], Optional[float], Optional[float]]:
        """
        Run product search using provided mysql_db_provider and product_service.
        
        Returns:
            Tuple of (product_cards, search_time, vector_score, bm25_score)
        """

        product_cards: List[ProductCard] = []
        search_time = None
        vector_score = None
        bm25_score = None
        
        if not products_query or not mysql_db_provider:
            return product_cards, search_time, vector_score, bm25_score

        try:
            if hasattr(products_query, "model_dump"):
                products_query = products_query.model_dump()

            logger.info(
                "Performing product search",
                extra={"products_query": products_query, "search_mode": self.search_mode},
            )

            # Use vector search if search_mode is "vector"
            # NOTE: For sessions with suffix "_vector", search_mode is set to "dialog_extraction"
            # and processing goes through dialog_extraction_service, not through this code path.
            # This code may be used for other cases where search_mode="vector" is explicitly set.
            if self.search_mode == "vector":
                try:
                    from app.services.vector_product_service import vector_product_service
                    
                    product_cards, search_time, vector_score, bm25_score = (
                        await vector_product_service.search_products(
                            products_query, mysql_db_provider
                        )
                    )
                    
                    if not product_cards:
                        # Fallback to MySQL search if vector search returns no results
                        logger.info(
                            "Vector search returned no results, falling back to MySQL search",
                            extra={"query": products_query},
                        )
                        async for mysql_db in mysql_db_provider():
                            product_cards = await self.product_service.search_products(
                                mysql_db, products_query
                            )
                            break
                except Exception as e:
                    logger.warning(
                        f"Vector search failed, falling back to MySQL search: {e}",
                        extra={"query": products_query},
                    )
                    # Fallback to MySQL search
                    async for mysql_db in mysql_db_provider():
                        product_cards = await self.product_service.search_products(
                            mysql_db, products_query
                        )
                        break
            else:
                # Use MySQL search (default)
                # Устанавливаем лимит по умолчанию, если не указан
                if not products_query.get("limit"):
                    products_query["limit"] = 10  # Ограничиваем до 10 товаров по умолчанию
                    logger.debug(
                        "No limit specified, setting default limit to 10",
                        extra={"query": products_query},
                    )
                
                async for mysql_db in mysql_db_provider():
                    logger.debug(
                        "Calling product_service.search_products",
                        extra={"query": products_query},
                    )
                    product_cards = await self.product_service.search_products(
                        mysql_db, products_query
                    )
                    
                    # Дополнительное ограничение на случай, если SQL не применил лимит
                    if len(product_cards) > 10:
                        logger.info(
                            f"Limiting product cards from {len(product_cards)} to 10",
                            extra={"original_count": len(product_cards)},
                        )
                        product_cards = product_cards[:10]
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

        return product_cards, search_time, vector_score, bm25_score


async def generate_and_persist_ai(
    db: AsyncSession,
    session_id: str,
    messages_for_ai: List[Dict[str, Any]],
    prompts: PromptFile,
    mysql_db_provider: Optional[Callable[[], AsyncGenerator]] = None,
    ai_service=default_ai_service,
    product_service=default_product_service,
    chat_service=default_chat_service,
    search_mode: str = "mysql",
) -> AIResponse:
    """Generate AI response, search products if requested, persist assistant message and return AIResponse.

    Services are injectable for easier testing and to follow Dependency Inversion.
    """

    # Step 1: classify user intent with lightweight classifier
    classifier_result = await ai_service.classify_query(
        messages_for_ai, prompts.class_prompt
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
            messages_for_ai, prompts.base_prompt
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

    # If classifier_result is valid and confident, handle accordingly
    full_response = None
    handler = AIRequestHandler(
        ai_service, product_service, prompts, messages_for_ai, search_mode=search_mode
    )
    if class_res and (class_res.confidence or 0) >= 0.8:
        intent = class_res.intent
        slots = class_res.slots or {}

        if intent == "search_products":
            full_response = await handler.handle_search_products(slots)
        elif intent == "navigate":
            full_response = await handler.handle_navigate(slots)
        elif intent == "list_sections":
            full_response = await handler.handle_list_sections()
        else:
            full_response = await handler.handle_text()

    else:
        # Not confident or classifier invalid — fall back to full generation
        full_response = await handler.handle_text()

    # Normalize and validate AI response using helper
    ai_text_response, products_query, navigation_info, product_cards = (
        _normalize_full_response(full_response)
    )

    # Log model answer for observability
    try:
        logger.info(
            "Model answer generated",
            extra={
                "text_snippet": (ai_text_response or "")[:400],
                "products_query": products_query,
                "navigation_info": navigation_info,
            },
        )
    except Exception:
        # avoid breaking the flow if logging fails
        logger.info("Model answer generated (fallback)")

    if not ai_text_response:
        raise RuntimeError("AI response generation failed or returned no text")

    # Optionally perform product search using provided mysql_db_provider
    import time
    search_start_time = time.time()
    
    search_time = None
    vector_score = None
    bm25_score = None
    
    if products_query and mysql_db_provider:
        product_cards, search_time, vector_score, bm25_score = await handler.perform_product_search(
            products_query, mysql_db_provider
        )
        # If search_time was not provided by the search method, calculate it
        if search_time is None:
            search_time = time.time() - search_start_time if products_query else None
    else:
        product_cards = []

    # If a product query was requested but no products were found,
    # override assistant text with a user-friendly fallback message.
    if products_query and not product_cards:
        ai_text_response = "К сожалению, по Вашему запросу ничего не найдено.\nПопробуйте переформулировать запрос."

    message_metadata = {
        "generated_by": settings.ai.provider,
        "search_mode": search_mode,
    }
    if search_time:
        message_metadata["search_time"] = search_time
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
    )

    # Persist message in DB
    await chat_service.add_message(db, session_id, ai_message)

    # Build and return AIResponse model instance
    ai_response = AIResponse(
        text=ai_text_response,
        products_query=products_query,
        navigation=nav_for_airesponse,
        product_cards=product_cards if product_cards else None,
        search_time=search_time,
        vector_score=vector_score,
        bm25_score=bm25_score,
    )
    
    return ai_response
