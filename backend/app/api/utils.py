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
