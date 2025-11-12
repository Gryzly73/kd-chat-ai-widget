"""
Connection manager for WebSocket connections.
"""

import asyncio
from typing import Callable, Dict, List, Optional, Set

from fastapi import WebSocket
from fastapi.websockets import WebSocketState

from app.core.logging import get_logger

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
            # Attempt to close actual websocket resource if available
            old_ws = self.active_connections.get(cid)
            try:
                if (
                    old_ws
                    and not old_ws.client_state == WebSocketState.DISCONNECTED
                ):
                    await old_ws.close()
            except Exception:
                logger.debug(
                    "Failed to close stale websocket resource",
                    connection_id=cid,
                )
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
        # NOTE: Do not cancel AI tasks on reconnect. Keep AI tasks running so
        # their results can be queued and delivered when the client reconnects.

        # Remove stale connections for the same client
        stale_connections = [
            cid
            for cid, ws in self.active_connections.items()
            if ws.client == websocket.client
        ]
        for cid in stale_connections:
            old_ws = self.active_connections.get(cid)
            try:
                if (
                    old_ws
                    and not old_ws.client_state == WebSocketState.DISCONNECTED
                ):
                    await old_ws.close()
            except Exception:
                logger.debug(
                    "Failed to close stale websocket resource",
                    connection_id=cid,
                )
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
            # Check connection state before sending
            if websocket.client_state == WebSocketState.CONNECTED:
                await websocket.send_text(message)
                logger.debug(
                    "Message sent successfully",
                    connection_id=connection_id,
                    message_length=len(message),
                )
            elif websocket.client_state == WebSocketState.DISCONNECTING:
                # WebSocket is closing, queue message
                session_id = self._find_session_for_connection(connection_id)
                if session_id:
                    self.pending_messages.setdefault(session_id, []).append(
                        message
                    )
                    self._limit_pending_messages(session_id)
                    logger.debug(
                        "WebSocket disconnecting, queued message",
                        session_id=session_id,
                        connection_id=connection_id,
                    )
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
                        state=str(websocket.client_state),
                    )
        except RuntimeError as e:
            # Handle "Cannot call send once a close message has been sent" and similar errors
            if "close" in str(e).lower() or "not connected" in str(e).lower():
                session_id = self._find_session_for_connection(connection_id)
                if session_id:
                    self.disconnect(connection_id, session_id)
                    self.pending_messages.setdefault(session_id, []).append(
                        message
                    )
                    self._limit_pending_messages(session_id)
                logger.debug(
                    "WebSocket closed, queued message",
                    connection_id=connection_id,
                    error=str(e),
                )
            else:
                raise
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

        logger.debug(
            "Sending message to session",
            session_id=session_id,
            connection_count=len(connections),
            message_length=len(message),
        )
        for connection_id in connections:
            await self.send_personal_message(message, connection_id)
        logger.debug(
            "Message sent to all connections in session",
            session_id=session_id,
        )

    def _find_session_for_connection(
        self, connection_id: str
    ) -> Optional[str]:
        for session_id, connections in self.session_connections.items():
            if connection_id in connections:
                return session_id
        return None


# Global connection manager
manager = ConnectionManager()
