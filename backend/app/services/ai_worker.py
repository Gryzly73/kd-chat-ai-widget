"""
AI orchestration worker: generate AI response, search products and persist message.
"""

import asyncio
import json
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.schemas.ai_response import AIResponse
from app.schemas.chat import ChatMessageCreate, ProductCard
from app.schemas.prompt import PromptFile
from app.services.ai_service import ai_service
from app.services.chat import chat_service
from app.services.product_service import product_service

logger = get_logger(__name__)


async def generate_and_persist_ai(
    db: AsyncSession,
    session_id: str,
    messages_for_ai: List[Dict[str, Any]],
    prompt: PromptFile,
    mysql_db_provider: Optional[Callable[[], AsyncGenerator]] = None,
) -> AIResponse:
    """Generate AI response, search products if requested, persist assistant message and return AIResponse."""
    # Step 1: classify user intent with lightweight classifier
    classifier_result = await ai_service.classify_query(messages_for_ai)

    # Pydantic model live import to validate classifier result
    from pydantic import ValidationError as PydanticValidationError

    from app.schemas.ai_response import ClassifierResponse

    try:
        class_res = ClassifierResponse(**classifier_result)
    except PydanticValidationError:
        # If classification failed to produce expected schema, fall back to direct generation
        logger.warning(
            "Classifier produced invalid schema, falling back to single-step generation",
            extra={"raw": classifier_result},
        )
        full_response = await ai_service.generate_response(
            messages_for_ai, prompt
        )
        if not full_response or not full_response.get("text"):
            raise RuntimeError(
                "AI response generation failed or returned no text"
            )
        # proceed with existing single-step flow
        classifier_result = None
        class_res = None

    # If classifier_result is valid and confident, handle accordingly
    full_response = None
    if class_res and (class_res.confidence or 0) >= 0.8:
        intent = class_res.intent
        slots = class_res.slots or {}

        if intent == "search_products":
            # Normalize slots into products_query and call product search
            products_query = {}
            products_query["keywords"] = (
                slots.get("keywords") if slots.get("keywords") else None
            )
            if slots.get("price_min") is not None:
                products_query["price_min"] = slots.get("price_min")
            if slots.get("price_max") is not None:
                products_query["price_max"] = slots.get("price_max")
            if slots.get("limit") is not None:
                products_query["limit"] = slots.get("limit")

            # Perform product search if provider available
            product_cards: List[ProductCard] = []
            if mysql_db_provider:
                async for mysql_db in mysql_db_provider():
                    product_cards = await product_service.search_products(
                        mysql_db, products_query
                    )
                    break

            full_response = {
                "text": f"Выполняю поиск {slots.get('keywords') or ''}".strip(),
                "products_query": products_query,
                "navigation": None,
                "product_cards": (
                    [pc.model_dump() for pc in product_cards]
                    if product_cards
                    else None
                ),
            }

        elif intent == "navigate":
            # Load site_map and include it into the prompt context for deterministic navigation
            from app.services.site_data.site_map_loader import get_site_map

            site_map = await get_site_map()

            # If site_map available, enrich the prompt by asking the model to pick a valid path
            if site_map:
                # Build navigation prompt that forces selection of the most specific
                # (leaf) section. Requirements:
                nav_prompt_content = (
                    "Доступные разделы сайта (site_map):\n"
                    + json.dumps(site_map, ensure_ascii=False, indent=2)
                    + "\n\nИнструкция: найдите самый специфичный (leaf) раздел, соответствующий запросу пользователя.\n"
                    + "Если есть несколько подходящих разделов — выберите тот, у которого самый длинный путь (url).\n"
                    + 'НЕЛЬЗЯ возвращать общие разделы верхнего уровня (например "Каталог"), если есть более конкретный раздел.\n'
                    + 'Верните только один JSON-объект с полями: {"name": "...", "url": "..."}.\n'
                    + 'Если ничего подходящего не найдено — верните {"name": null, "url": null}. '
                )

                # include last user message (if any) so the model can match site_map
                # against the actual user query; fall back to empty string
                last_user_content = ""
                if messages_for_ai:
                    last_msg = messages_for_ai[-1]
                    if (
                        isinstance(last_msg, dict)
                        and last_msg.get("message_type") == "user"
                    ):
                        last_user_content = last_msg.get("content", "")

                # call generator with augmented prompt: system, user query, then site_map+instructions
                augmented_messages = [
                    {"role": "system", "content": prompt.content},
                    {"role": "user", "content": last_user_content},
                    {"role": "user", "content": nav_prompt_content},
                ]
                try:
                    nav_resp = await ai_service.generate_response(
                        augmented_messages, prompt
                    )
                except Exception:
                    logger.exception(
                        "Navigation generation failed, falling back to slots"
                    )
                    nav_resp = None

                if nav_resp and isinstance(nav_resp, dict):
                    # Expect nav_resp to contain navigation object
                    nav = nav_resp.get("navigation") or nav_resp
                    if isinstance(nav, dict) and (
                        nav.get("url") or nav.get("name")
                    ):
                        full_response = {
                            "text": f"Перехожу к {nav.get('name') or nav.get('url')}",
                            "products_query": None,
                            "navigation": {
                                "name": nav.get("name"),
                                "url": nav.get("url"),
                            },
                            "product_cards": None,
                        }
                # if nav_resp didn't yield valid navigation, fallback to simple slots mapping
            if not full_response:
                nav = {
                    "name": slots.get("name") or slots.get("category"),
                    "url": slots.get("url"),
                }
                full_response = {
                    "text": f"Перехожу к {nav.get('name') or nav.get('url')}",
                    "products_query": None,
                    "navigation": nav,
                    "product_cards": None,
                }

        else:
            # For text_only or unknown intents, ask the main generator to produce final answer
            full_response = await ai_service.generate_response(
                messages_for_ai, prompt
            )

    else:
        # Not confident or classifier invalid — fall back to full generation
        full_response = await ai_service.generate_response(
            messages_for_ai, prompt
        )

    if not full_response or not full_response.get("text"):
        raise RuntimeError("AI response generation failed or returned no text")

    # Normalize and validate AI response using Pydantic model when possible
    from pydantic import ValidationError

    ai_text_response = None
    products_query = None
    navigation_info = None
    product_cards: List[ProductCard] = []

    try:
        ai_resp = (
            AIResponse(**full_response)
            if isinstance(full_response, dict)
            else full_response
        )
        ai_text_response = ai_resp.text
        products_query = ai_resp.products_query
        navigation_info = ai_resp.navigation
        # Convert product_cards from AI into ProductCard models if present
        if ai_resp.product_cards:
            for pc in ai_resp.product_cards:
                if isinstance(pc, ProductCard):
                    product_cards.append(pc)
                elif isinstance(pc, dict):
                    try:
                        product_cards.append(ProductCard(**pc))
                    except Exception:
                        logger.warning(
                            "Invalid product card from AI", extra={"card": pc}
                        )
    except ValidationError as ve:
        logger.warning(
            "AIResponse validation failed in worker", extra={"errors": str(ve)}
        )
        # Fallback to raw dict extraction
        ai_text_response = full_response.get("text")
        products_query = full_response.get("products_query")
        navigation_info = full_response.get("navigation")
        raw_cards = full_response.get("product_cards")
        if raw_cards and isinstance(raw_cards, list):
            for pc in raw_cards:
                if isinstance(pc, ProductCard):
                    product_cards.append(pc)
                elif isinstance(pc, dict):
                    try:
                        product_cards.append(ProductCard(**pc))
                    except Exception:
                        logger.warning(
                            "Invalid product card from AI", extra={"card": pc}
                        )

    # Ensure ai_text_response set
    if not ai_text_response:
        raise RuntimeError("AI response generation failed or returned no text")

    # Optionally perform product search using provided mysql_db_provider
    if products_query and mysql_db_provider:
        try:
            # Coerce Pydantic model to dict if needed
            if hasattr(products_query, "model_dump"):
                products_query = products_query.model_dump()

            logger.info(
                "Performing product search",
                extra={"products_query": products_query},
            )

            # mysql_db_provider is a callable returning an async generator/context provider
            async for mysql_db in mysql_db_provider():
                logger.debug(
                    "Calling product_service.search_products",
                    extra={"query": products_query},
                )
                product_cards = await product_service.search_products(
                    mysql_db, products_query
                )
                # If no products found, try a fallback using keywords if available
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
                        product_cards = await product_service.search_products(
                            mysql_db, fallback_params
                        )
                break
        except Exception as exc:
            logger.exception(
                "Product search failed, continuing without products",
                extra={"error": str(exc)},
            )
            # Don't raise: product search is optional
            product_cards = []

    message_metadata = {"generated_by": "yandexgpt"}
    if products_query:
        message_metadata["products_query"] = products_query
    if navigation_info:
        message_metadata["navigation_info"] = navigation_info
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
        navigation=navigation_info,
        product_cards=product_cards if product_cards else None,
    )

    return ai_response
