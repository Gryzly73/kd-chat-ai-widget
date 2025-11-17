"""
Chat service for managing chat sessions and messages
"""

from typing import Any, Dict, List, Optional

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.logging import get_logger
from app.models.chat import ChatMessage, ChatSession
from app.schemas.chat import (
    ChatHistoryResponse,
    ChatMessageCreate,
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionResponse,
)

logger = get_logger(__name__)


class ChatService:
    """Service for managing chat operations"""

    async def create_session(
        self, db: AsyncSession, session_data: ChatSessionCreate
    ) -> ChatSessionResponse:
        """
        Create a new chat session

        Args:
            db: Database session
            session_data: Session creation data

        Returns:
            ChatSessionResponse: Created session data
        """
        try:
            # Check if session already exists
            existing_session = await self.get_session_by_session_id(
                db, session_data.session_id
            )

            if existing_session:
                logger.info(
                    "Session already exists",
                    session_id=session_data.session_id,
                )
                return existing_session

            # Create new session
            db_session = ChatSession(
                session_id=session_data.session_id,
                user_ip=session_data.user_ip,
                user_agent=session_data.user_agent,
            )

            db.add(db_session)
            await db.commit()
            await db.refresh(db_session)

            # Load messages explicitly to avoid lazy loading error
            result = await db.execute(
                select(ChatSession)
                .options(selectinload(ChatSession.messages))
                .where(ChatSession.id == db_session.id)
            )
            db_session_with_messages = result.scalar_one()

            logger.info(
                "Chat session created", session_id=session_data.session_id
            )

            return ChatSessionResponse.from_orm(db_session_with_messages)

        except Exception as e:
            await db.rollback()
            logger.error("Failed to create chat session", error=str(e))
            raise

    async def get_session_by_session_id(
        self, db: AsyncSession, session_id: str
    ) -> Optional[ChatSessionResponse]:
        """
        Get chat session by session ID

        Args:
            db: Database session
            session_id: Session identifier

        Returns:
            Optional[ChatSessionResponse]: Session data if found
        """
        try:
            result = await db.execute(
                select(ChatSession)
                .options(selectinload(ChatSession.messages))
                .where(ChatSession.session_id == session_id)
            )

            session = result.scalar_one_or_none()

            if session:
                return ChatSessionResponse.from_orm(session)

            return None

        except Exception as e:
            logger.error(
                "Failed to get chat session",
                session_id=session_id,
                error=str(e),
            )
            raise

    async def add_message(
        self,
        db: AsyncSession,
        session_id: str,
        message_data: ChatMessageCreate,
    ) -> ChatMessageResponse:
        """
        Add a message to chat session

        Args:
            db: Database session
            session_id: Session identifier
            message_data: Message data

        Returns:
            ChatMessageResponse: Created message data
        """
        try:
            # Get session
            session = await self.get_session_by_session_id(db, session_id)
            if not session:
                raise ValueError(f"Session not found: {session_id}")

            # Create message
            db_message = ChatMessage(
                session_id=session.id,
                message_type=message_data.message_type,
                content=message_data.content,
                message_metadata=message_data.message_metadata or {},
                correlation_id=getattr(message_data, "correlation_id", None),
            )

            db.add(db_message)
            await db.commit()
            await db.refresh(db_message)

            logger.info(
                "Message added to chat",
                session_id=session_id,
                message_type=message_data.message_type,
                content_length=len(message_data.content),
            )

            return ChatMessageResponse.from_orm(db_message)

        except Exception as e:
            await db.rollback()
            logger.error(
                "Failed to add message", session_id=session_id, error=str(e)
            )
            raise

    async def get_chat_history(
        self,
        db: AsyncSession,
        session_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> ChatHistoryResponse:
        """
        Get chat history for a session

        Args:
            db: Database session
            session_id: Session identifier
            limit: Maximum number of messages
            offset: Number of messages to skip

        Returns:
            ChatHistoryResponse: Chat history data
        """
        try:
            # Get session
            session = await self.get_session_by_session_id(db, session_id)
            if not session:
                raise ValueError(f"Session not found: {session_id}")

            # Get total count
            count_result = await db.execute(
                select(func.count(ChatMessage.id)).where(
                    ChatMessage.session_id == session.id
                )
            )
            total_count = count_result.scalar()

            # Get messages
            messages_result = await db.execute(
                select(ChatMessage)
                .where(ChatMessage.session_id == session.id)
                .order_by(desc(ChatMessage.timestamp))
                .limit(limit)
                .offset(offset)
            )

            messages = messages_result.scalars().all()

            # Convert to response format
            message_responses = [
                ChatMessageResponse.from_orm(msg) for msg in reversed(messages)
            ]

            has_more = (offset + len(messages)) < total_count

            return ChatHistoryResponse(
                session_id=session_id,
                messages=message_responses,
                total_count=total_count,
                has_more=has_more,
            )

        except Exception as e:
            logger.error(
                "Failed to get chat history",
                session_id=session_id,
                error=str(e),
            )
            raise

    async def get_messages_for_ai(
        self, db: AsyncSession, session_id: str, limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get recent messages formatted for AI processing

        Args:
            db: Database session
            session_id: Session identifier
            limit: Maximum number of recent messages

        Returns:
            List[Dict[str, Any]]: Messages formatted for AI
        """
        try:
            # Get session
            session = await self.get_session_by_session_id(db, session_id)
            if not session:
                return []

            # Get recent messages
            messages_result = await db.execute(
                select(ChatMessage)
                .where(ChatMessage.session_id == session.id)
                .order_by(desc(ChatMessage.timestamp))
                .limit(limit)
            )

            messages = messages_result.scalars().all()

            # Format for AI (reverse to chronological order)
            formatted_messages = []
            for msg in reversed(messages):
                formatted_messages.append(
                    {
                        "message_type": msg.message_type,
                        "content": msg.content,
                        "timestamp": msg.timestamp.isoformat(),
                        "message_metadata": msg.message_metadata,
                    }
                )

            return formatted_messages

        except Exception as e:
            logger.error(
                "Failed to get messages for AI",
                session_id=session_id,
                error=str(e),
            )
            return []


# Singleton instance
chat_service = ChatService()
