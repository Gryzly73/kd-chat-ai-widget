"""
Utility helpers for WebSocket API.
"""

from typing import Any, Dict, List

from app.api.ws_connection_manager import manager
from app.schemas.chat import ProductCard, WebSocketMessage


async def send_session_message(
    session_id: str, message: WebSocketMessage
) -> None:
    """Send JSON message to session via manager, queueing if disconnected."""
    from app.core.logging import get_logger
    logger = get_logger(__name__)
    
    message_json = message.model_dump_json()
    logger.debug(
        "Sending session message",
        session_id=session_id,
        message_type=message.type,
        message_length=len(message_json),
        has_product_cards=bool(message.product_cards),
        product_cards_count=len(message.product_cards) if message.product_cards else 0,
    )
    await manager.send_to_session(message_json, session_id)
    logger.debug(
        "Session message sent",
        session_id=session_id,
        message_type=message.type,
    )


async def send_session_error(session_id: str, error_text: str) -> None:
    """Send standardized error message to session."""
    err = WebSocketMessage(
        type="error", error=error_text, session_id=session_id
    )
    await send_session_message(session_id, err)


def format_ai_message(
    text: str,
    session_id: str,
    product_cards: List[ProductCard] | None = None,
    navigation_info: Dict[str, str] | None = None,
    metrics: Dict[str, Any] | None = None,
) -> WebSocketMessage:
    """Create standardized ai_response WebSocketMessage payload."""
    metadata = {"streaming": False, "complete": True}
    if metrics:
        metadata.update(metrics)
    
    return WebSocketMessage(
        type="ai_response",
        content=text,
        session_id=session_id,
        message_metadata=metadata,
        product_cards=product_cards if product_cards else None,
        navigation_info=navigation_info if navigation_info else None,
    )


def format_dialog_extraction_message(
    result: Dict[str, Any], session_id: str
) -> WebSocketMessage:
    """Format dialog extraction result as WebSocketMessage."""
    result_type = result.get("type", "unknown")
    message = result.get("message", "")
    question = result.get("question", "")  # Some results have "question" instead of "message"
    extracted_fields = result.get("extracted_fields", {})
    show_search_button = result.get("show_search_button", False)
    
    # If message is empty but question exists, use question
    if not message and question:
        message = question
    
    # If still empty, provide a default message based on type
    if not message:
        if result_type == "needs_user_clarification":
            message = question or "Пожалуйста, уточните ваш запрос."
        elif result_type == "needs_query_clarification":
            message = question or "Пожалуйста, уточните название или категорию товара."
        elif result_type == "needs_characteristics_clarification":
            message = question or "Пожалуйста, уточните характеристики товара."
        elif result_type == "name_confirmation":
            message = "Пожалуйста, подтвердите параметры поиска."
        elif result_type == "characteristics_confirmation":
            message = "Пожалуйста, подтвердите характеристики товара."
        elif result_type == "ready_for_search":
            # Убрано сообщение "Готово к поиску" - пользователь сам решает, когда начать поиск
            # Кнопка "Начать поиск" уже отображается, дополнительное сообщение не нужно
            message = ""  # Пустое сообщение - кнопка поиска уже показывает готовность
        elif result_type == "text_response":
            # Текстовый ответ от LLM для text_only запросов
            message = result.get("message", "Обрабатываю ваш запрос...")
        elif result_type == "error":
            message = result.get("message", "Произошла ошибка при обработке запроса.")
        else:
            message = "Обрабатываю ваш запрос..."
    
    # Build metadata
    metadata = {
        "streaming": False,
        "complete": True,
        "dialog_extraction_type": result_type,
        "show_search_button": show_search_button,
    }
    
    # Add extracted fields to metadata
    if extracted_fields:
        metadata["extracted_fields"] = extracted_fields
    
    # Handle confirm_clear_context type separately
    if result_type == "confirm_clear_context":
        # Return a special message type for clear context confirmation
        return WebSocketMessage(
            type="confirm_clear_context",
            content=message,
            session_id=session_id,
            message_metadata=metadata,
        )
    
    # Format message with extracted fields if available
    # НЕ добавляем характеристики в текст сообщения - они уже есть в message_metadata
    # и будут отображаться отдельным блоком в frontend (если нужно)
    # Убрали дублирование, так как информация уже есть в основном сообщении
    
    return WebSocketMessage(
        type="dialog_extraction_response",
        content=message,
        session_id=session_id,
        message_metadata=metadata,
    )
