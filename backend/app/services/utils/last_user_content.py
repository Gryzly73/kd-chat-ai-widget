from contextlib import suppress
from typing import Any, Dict, List, Optional

from app.core.logging import get_logger
from app.database.connection import acquire_background_db_session
from app.services.chat import chat_service
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)


def _is_system_generated_user_message(message: Dict[str, Any]) -> bool:
    """Detect system-generated user messages (e.g., image upload placeholders)."""
    metadata = message.get("message_metadata") or {}
    action = (
        metadata.get("action") or metadata.get("generated_by") or ""
    ).lower()
    if action in {"product_search", "product_search_vlm"}:
        return True

    content = (message.get("content") or "").strip().lower()
    if content.startswith("поиск товаров по изображению"):
        return True

    return False


def _extract_last_user_message(messages: List[Dict[str, Any]]) -> str:
    for msg in reversed(messages):
        if not isinstance(msg, dict):
            continue
        role = msg.get("role")
        msg_type = msg.get("message_type")
        if role != "user" and msg_type != "user":
            continue
        if _is_system_generated_user_message(msg):
            continue
        return msg.get("content", "") or ""
    return ""


async def get_last_user_content(
    messages: List[Dict[str, Any]],
    session_id: Optional[str] = None,
    db: Optional[AsyncSession] = None,
) -> str:
    """Return content of the last genuine user message, skipping system-generated entries."""
    user_content = _extract_last_user_message(messages)

    if not user_content and session_id:
        owned_session = False
        session = db
        if session is None:
            try:
                session = await acquire_background_db_session()
                owned_session = True
            except Exception as e:
                logger.exception(
                    "Failed to acquire database session for last user content",
                    session_id=session_id,
                    error=str(e),
                )
                session = None

        if session is not None:
            try:
                recent = await chat_service.get_messages_for_ai(
                    session, session_id, limit=10
                )
                user_content = _extract_last_user_message(recent)
            except Exception as e:
                logger.exception(
                    "Failed to load last user content from DB",
                    session_id=session_id,
                    error=str(e),
                )
            finally:
                if owned_session:
                    with suppress(Exception):
                        await session.close()

    logger.info("Last user content", extra={"user_content": user_content})
    return user_content
