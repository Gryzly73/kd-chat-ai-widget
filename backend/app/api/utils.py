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
    await manager.send_to_session(message.model_dump_json(), session_id)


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
    extracted_fields = result.get("extracted_fields", {})
    show_search_button = result.get("show_search_button", False)
    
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
    
    # Format message with extracted fields if available
    if extracted_fields and result_type in ["ready_for_search", "confirmation"]:
        # Add formatted fields to message
        filled_fields = {k: v for k, v in extracted_fields.items() if v and v.strip()}
        if filled_fields:
            fields_text = "\n\nНайденные характеристики:\n"
            for key, value in filled_fields.items():
                if not key.startswith("exclude_"):
                    fields_text += f"  • {key}: {value}\n"
            message += fields_text
    
    return WebSocketMessage(
        type="dialog_extraction_response",
        content=message,
        session_id=session_id,
        message_metadata=metadata,
    )
