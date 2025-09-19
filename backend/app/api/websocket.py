"""
WebSocket handler for real-time chat functionality
"""

import asyncio
import json
from typing import Dict, List, Optional, Set

from app.core.logging import get_logger
from app.database.connection import get_db
from app.schemas.chat import (
    ChatMessageCreate,
    ChatSessionCreate,
    WebSocketMessage,
)
from app.services.ai_service import ai_service
from app.services.chat import chat_service
from fastapi import Depends, WebSocket, WebSocketDisconnect
from fastapi.websockets import WebSocketState
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)


class ConnectionManager:
    """Manages WebSocket connections with reconnect support"""

    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.session_connections: Dict[str, Set[str]] = {}
        # pending outgoing messages for sessions with no active websocket
        self.pending_messages: Dict[str, List[str]] = {}
        # add tracking of active AI tasks
        self.active_ai_tasks: Dict[str, asyncio.Task] = {}
        # Maximum number of pending messages per session
        self.max_pending_messages = 100

    async def cancel_ai_task_for_session(self, session_id: str):
        """Cancel any active AI task for a session"""
        task = self.active_ai_tasks.pop(session_id, None)
        if task and not task.done():
            task.cancel()
            logger.info("Cancelled AI task for session", session_id=session_id)

    def _limit_pending_messages(self, session_id: str):
        """Limit pending messages to prevent memory overflow"""
        if session_id in self.pending_messages:
            pending = self.pending_messages[session_id]
            if len(pending) > self.max_pending_messages:
                # Keep only the latest messages
                self.pending_messages[session_id] = pending[
                    -self.max_pending_messages :
                ]
                logger.warning(
                    "Truncated pending messages for session",
                    session_id=session_id,
                    old_count=len(pending),
                    new_count=len(self.pending_messages[session_id]),
                )

    async def connect(
        self, websocket: WebSocket, connection_id: str, session_id: str
    ):
        """Accept and store WebSocket connection, remove stale connections"""
        await websocket.accept()

        # Remove stale connections for the same client
        stale_connections = [
            cid
            for cid, ws in self.active_connections.items()
            if ws.client == websocket.client
        ]
        for cid in stale_connections:
            self.disconnect(cid, session_id)

        self.active_connections[connection_id] = websocket
        self.session_connections.setdefault(session_id, set()).add(
            connection_id
        )
        logger.info(
            "WebSocket connected",
            connection_id=connection_id,
            session_id=session_id,
        )

    async def reconnect(
        self, websocket: WebSocket, connection_id: str, session_id: str
    ):
        """Re-register connection and cancel old AI tasks"""
        # Cancel any active AI tasks for this session
        await self.cancel_ai_task_for_session(session_id)

        # Remove stale connections for the same client
        stale_connections = [
            cid
            for cid, ws in self.active_connections.items()
            if ws.client == websocket.client
        ]
        for cid in stale_connections:
            self.disconnect(cid, session_id)

        self.active_connections[connection_id] = websocket
        self.session_connections.setdefault(session_id, set()).add(
            connection_id
        )
        logger.info(
            "WebSocket reconnected",
            connection_id=connection_id,
            session_id=session_id,
        )

        # Flush any pending messages for this session to the newly registered connection
        pending = self.pending_messages.pop(session_id, None)
        if pending:
            logger.info(
                "Flushing pending messages for session",
                session_id=session_id,
                pending_count=len(pending),
            )
            for msg in pending:
                try:
                    # send to the newly reconnected connection
                    await self.send_personal_message(msg, connection_id)
                except Exception as e:
                    logger.error(
                        "Failed to flush pending message",
                        session_id=session_id,
                        error=str(e),
                    )
                    # If flushing fails, push remaining messages back to pending queue
                    remaining = pending[pending.index(msg) :]
                    self.pending_messages.setdefault(session_id, []).extend(
                        remaining
                    )
                    break

    def disconnect(self, connection_id: str, session_id: str):
        """Remove WebSocket connection"""
        self.active_connections.pop(connection_id, None)
        if session_id in self.session_connections:
            self.session_connections[session_id].discard(connection_id)
            if not self.session_connections[session_id]:
                del self.session_connections[session_id]
        logger.info(
            "WebSocket disconnected",
            connection_id=connection_id,
            session_id=session_id,
        )

    def get_active_connection_for_session(
        self, session_id: str
    ) -> Optional[str]:
        """Return any active connection_id for a session"""
        connections = self.session_connections.get(session_id)
        if connections:
            return next(iter(connections))
        return None

    async def send_personal_message(self, message: str, connection_id: str):
        """Send message to specific connection, remove if stale"""
        websocket = self.active_connections.get(connection_id)
        if not websocket:
            # cannot determine session here reliably; caller should use send_to_session when possible
            logger.debug(
                "Attempted to send to missing connection_id, dropping or requeueing not possible",
                connection_id=connection_id,
            )
            return

        try:
            if websocket.client_state == WebSocketState.CONNECTED:
                await websocket.send_text(message)
            else:
                # not really connected → move to queue
                session_id = self._find_session_for_connection(connection_id)
                if session_id:
                    self.disconnect(connection_id, session_id)
                    self.pending_messages.setdefault(session_id, []).append(
                        message
                    )
                    self._limit_pending_messages(session_id)
                    logger.info(
                        "Connection not active, queued message",
                        session_id=session_id,
                        connection_id=connection_id,
                    )
        except Exception as e:
            session_id = self._find_session_for_connection(connection_id)
            if session_id:
                self.disconnect(connection_id, session_id)
                self.pending_messages.setdefault(session_id, []).append(
                    message
                )
                self._limit_pending_messages(session_id)
            logger.error(
                "Failed to send message, queued for later",
                connection_id=connection_id,
                error=str(e),
            )

    async def send_to_session(self, message: str, session_id: str):
        """Send message to all active connections in session or queue if no active connections"""
        connections = list(self.session_connections.get(session_id, []))
        if not connections:
            # No active connections: queue message for later delivery
            self.pending_messages.setdefault(session_id, []).append(message)
            self._limit_pending_messages(session_id)
            logger.info(
                "No active connections for session — queued message",
                session_id=session_id,
                queued_count=len(self.pending_messages[session_id]),
            )
            return

        for connection_id in connections:
            await self.send_personal_message(message, connection_id)

    def _find_session_for_connection(
        self, connection_id: str
    ) -> Optional[str]:
        for session_id, connections in self.session_connections.items():
            if connection_id in connections:
                return session_id
        return None


# Global connection manager
manager = ConnectionManager()


async def websocket_handler(
    websocket: WebSocket, session_id: str, db: AsyncSession
):
    """Handle chat websocket with reconnect support"""
    connection_id = f"{session_id}_{id(websocket)}"
    await manager.connect(websocket, connection_id, session_id)

    async def send_error(error_text: str):
        # Use send_to_session so message is queued if client disconnected
        error_msg = WebSocketMessage(
            type="error", error=error_text, session_id=session_id
        )
        await manager.send_to_session(error_msg.model_dump_json(), session_id)

    async def generate_and_send_ai(
        messages_for_ai: list, session_id: str, connection_id: str
    ):
        """Generate AI response safely and deliver to session"""
        try:
            # Check if connection is still active before starting AI generation
            if not manager.get_active_connection_for_session(session_id):
                logger.info(
                    "No active connection for session, skipping AI generation",
                    session_id=session_id,
                )
                return

            full_response = await ai_service.generate_response(messages_for_ai)

            if not full_response:
                await send_error("AI response generation failed")
                return

            # Check connection again before sending response
            if not manager.get_active_connection_for_session(session_id):
                logger.info(
                    "Connection lost during AI generation, skipping response",
                    session_id=session_id,
                )
                return

            ai_message = ChatMessageCreate(
                message_type="assistant",
                content=full_response,
                metadata={"generated_by": "yandexgpt"},
            )
            await chat_service.add_message(db, session_id, ai_message)

            complete_msg = WebSocketMessage(
                type="ai_response",
                content=full_response,
                session_id=session_id,
                metadata={"streaming": False, "complete": True},
            )

            await manager.send_to_session(
                complete_msg.model_dump_json(), session_id
            )

        except asyncio.CancelledError:
            logger.info("AI generation cancelled", session_id=session_id)
        except asyncio.TimeoutError:
            await send_error("AI response timed out")
        except Exception as e:
            await send_error(f"AI generation error: {str(e)}")
        finally:
            # Remove task from active tasks
            manager.active_ai_tasks.pop(session_id, None)

    try:
        # Create or reuse session
        session_data = ChatSessionCreate(
            session_id=session_id,
            user_ip=websocket.client.host if websocket.client else None,
            user_agent=(
                websocket.headers.get("user-agent")
                if hasattr(websocket, "headers")
                else None
            ),
        )
        await chat_service.create_session(db, session_data)

        # Notify client of initial connection (this will queue if send fails)
        connection_msg = WebSocketMessage(
            type="connection",
            content="Connected to chat",
            session_id=session_id,
            metadata={"status": "connected"},
        )
        await manager.send_to_session(
            connection_msg.model_dump_json(), session_id
        )

        while True:
            if websocket.client_state != WebSocketState.CONNECTED:
                logger.info(
                    "WebSocket not connected, breaking loop",
                    session_id=session_id,
                )
                break
            try:
                # Double-check connection state before attempting to receive
                if websocket.client_state != WebSocketState.CONNECTED:
                    logger.info(
                        "WebSocket state changed during receive attempt",
                        session_id=session_id,
                    )
                    break

                # Increased timeout to 60 seconds and added ping-pong handling
                data = await asyncio.wait_for(
                    websocket.receive_text(), timeout=60.0
                )

                # Handle ping-pong messages FIRST, before JSON parsing
                if data == "__ping__":
                    try:
                        await websocket.send_text("__pong__")
                        logger.debug(
                            "Sent pong response", session_id=session_id
                        )
                        continue
                    except Exception as e:
                        logger.error(
                            "Failed to send pong",
                            session_id=session_id,
                            error=str(e),
                        )
                        break
                elif data == "__pong__":
                    logger.debug(
                        "Received pong from client", session_id=session_id
                    )
                    continue

                # Only try to parse as JSON if it's not a ping-pong message
                try:
                    ws_message = WebSocketMessage(**json.loads(data))
                except json.JSONDecodeError as e:
                    logger.warning(
                        "Invalid JSON message received",
                        session_id=session_id,
                        data=data,
                        error=str(e),
                    )
                    await send_error("Invalid message format")
                    continue

                if ws_message.type == "user_message" and ws_message.content:
                    # Cancel any existing AI task for this session
                    await manager.cancel_ai_task_for_session(session_id)

                    user_message = ChatMessageCreate(
                        message_type="user",
                        content=ws_message.content,
                        message_metadata=ws_message.message_metadata or {},
                    )
                    await chat_service.add_message(
                        db, session_id, user_message
                    )

                    messages_for_ai = await chat_service.get_messages_for_ai(
                        db, session_id, limit=10
                    )

                    # Create and track AI task
                    ai_task = asyncio.create_task(
                        generate_and_send_ai(
                            messages_for_ai, session_id, connection_id
                        )
                    )
                    manager.active_ai_tasks[session_id] = ai_task

                elif ws_message.type == "reconnect":
                    # Cancel any existing AI tasks
                    await manager.cancel_ai_task_for_session(session_id)

                    old_connection_id = connection_id
                    connection_id = f"{session_id}_{id(websocket)}"
                    await manager.reconnect(
                        websocket, connection_id, session_id
                    )

                    logger.info(
                        "Client reconnected",
                        old_connection_id=old_connection_id,
                        new_connection_id=connection_id,
                        session_id=session_id,
                    )
                    reconnect_msg = WebSocketMessage(
                        type="connection",
                        content="Reconnected to chat",
                        session_id=session_id,
                        metadata={"status": "reconnected"},
                    )
                    await manager.send_to_session(
                        reconnect_msg.model_dump_json(), session_id
                    )

            except asyncio.TimeoutError:
                # Send ping to check if connection is still alive
                try:
                    if websocket.client_state == WebSocketState.CONNECTED:
                        await websocket.ping()
                        logger.debug(
                            "Sent ping to check connection",
                            session_id=session_id,
                        )
                except Exception as e:
                    logger.info(
                        "Connection lost during ping",
                        session_id=session_id,
                        error=str(e),
                    )
                    break
            except WebSocketDisconnect:
                logger.info(
                    "WebSocket disconnected normally", session_id=session_id
                )
                break
            except RuntimeError as e:
                if "WebSocket is not connected" in str(e):
                    logger.info(
                        "WebSocket connection lost during operation",
                        session_id=session_id,
                        error=str(e),
                    )
                    break
                else:
                    logger.error(
                        "WebSocket runtime error",
                        session_id=session_id,
                        error=str(e),
                    )
                    break
            except Exception as e:
                logger.exception(
                    "Error processing message", session_id=session_id
                )
                try:
                    await send_error(f"Message processing error: {str(e)}")
                except Exception:
                    logger.error(
                        "Failed to send error message, breaking connection",
                        session_id=session_id,
                    )
                    break

    finally:
        # Cancel any active AI tasks for this session
        await manager.cancel_ai_task_for_session(session_id)
        manager.disconnect(connection_id, session_id)
        logger.info("WebSocket disconnected", session_id=session_id)


async def websocket_endpoint(
    websocket: WebSocket, session_id: str, db: AsyncSession = Depends(get_db)
):
    """
    WebSocket endpoint for chat functionality (with FastAPI dependencies)
    """
    await websocket_handler(websocket, session_id, db)
