"""
WebSocket handler for real-time chat functionality
"""

import asyncio
import json
from typing import Callable, List, Optional

from fastapi import Depends, WebSocket, WebSocketDisconnect
from fastapi.websockets import WebSocketState
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.utils import (
    format_ai_message,
    send_session_error,
    send_session_message,
)
from app.api.ws_connection_manager import manager
from app.core.logging import get_logger
from app.database.connection import get_db
from app.database.mysql_connection import mysql_db_provider
from app.schemas.chat import (
    ChatMessageCreate,
    ChatSessionCreate,
    WebSocketMessage,
)
from app.schemas.prompt import PromptFile
from app.services.ai_worker import generate_and_persist_ai
from app.services.chat import chat_service

logger = get_logger(__name__)


async def websocket_handler(
    websocket: WebSocket, session_id: str, db: AsyncSession
) -> None:
    """Handle chat websocket with reconnect support."""
    connection_id = f"{session_id}_{id(websocket)}"
    await manager.connect(websocket, connection_id, session_id)

    # Determine search mode based on session_id suffix
    search_mode = "mysql"  # Default mode
    if session_id.endswith("_vector"):
        search_mode = "dialog_extraction"  # Changed from "vector" to "dialog_extraction"
    elif session_id.endswith("_mysql"):
        search_mode = "mysql"
    
    logger.info(
        "WebSocket connection established",
        extra={"session_id": session_id, "search_mode": search_mode},
    )

    async def _run_ai_task(messages_for_ai: List[dict]) -> None:
        """Run AI orchestration and send result to session safely."""
        try:
            # Load prompts via existing provider
            from app.services.prompts.prompts import get_prompts

            prompts: PromptFile = await get_prompts()

            payload = await generate_and_persist_ai(
                db, session_id, messages_for_ai, prompts, mysql_db_provider(),
                search_mode=search_mode
            )

            # Expect generate_and_persist_ai to return an AIResponse instance
            from app.schemas.ai_response import AIResponse

            if isinstance(payload, AIResponse):
                ai_resp = payload
            else:
                logger.warning(
                    "AI payload is not AIResponse, skipping send",
                    session_id=session_id,
                )
                return

            # Always attempt to send (send_session_message will queue if no active connections)
            ai_text = ai_resp.text
            product_cards = ai_resp.product_cards
            navigation = ai_resp.navigation

            # Convert product_cards to serializable dicts if present
            product_cards_out = None
            if product_cards:
                product_cards_out = [
                    pc.model_dump() if hasattr(pc, "model_dump") else pc
                    for pc in product_cards
                ]

            # Get metrics from payload if available
            metrics = {}
            if hasattr(ai_resp, "search_time") and ai_resp.search_time is not None:
                metrics["search_time"] = ai_resp.search_time
            if hasattr(ai_resp, "vector_score") and ai_resp.vector_score is not None:
                metrics["vector_score"] = ai_resp.vector_score
            if hasattr(ai_resp, "bm25_score") and ai_resp.bm25_score is not None:
                metrics["bm25_score"] = ai_resp.bm25_score
            
            msg = format_ai_message(
                ai_text, session_id, product_cards_out, navigation, metrics=metrics
            )
            await send_session_message(session_id, msg)

        except asyncio.CancelledError:
            logger.info("AI generation cancelled", session_id=session_id)
        except asyncio.TimeoutError:
            await send_session_error(session_id, "AI response timed out")
        except Exception as e:
            await send_session_error(
                session_id, f"AI generation error: {str(e)}"
            )
        finally:
            # Use manager method to cancel/populate task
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
                    await send_session_error(
                        session_id, "Invalid message format"
                    )
                    continue

                if ws_message.type == "user_message" and ws_message.content:
                    logger.info(
                        "Received user message",
                        session_id=session_id,
                        content_length=len(ws_message.content),
                        search_mode=search_mode,
                    )

                    # ### DO NOT CANCEL ANY EXISTING AI TASK FOR THIS SESSION
                    # ### Cancel any existing AI task for this session
                    # await manager.cancel_ai_task_for_session(session_id)

                    user_message = ChatMessageCreate(
                        message_type="user",
                        content=ws_message.content,
                        message_metadata=ws_message.message_metadata or {},
                    )
                    await chat_service.add_message(
                        db, session_id, user_message
                    )

                    # Handle dialog_extraction mode differently
                    if search_mode == "dialog_extraction":
                        from app.services.dialog_extraction import dialog_extraction_service
                        
                        # Process message through dialog extraction service
                        result = await dialog_extraction_service.process_message(
                            session_id, ws_message.content
                        )
                        
                        # Format and send response
                        from app.api.utils import format_dialog_extraction_message
                        msg = format_dialog_extraction_message(
                            result, session_id
                        )
                        await send_session_message(session_id, msg)
                    else:
                        # Original flow for mysql/vector modes
                        messages_for_ai = await chat_service.get_messages_for_ai(
                            db, session_id, limit=10
                        )

                        logger.info(
                            "Starting AI task",
                            session_id=session_id,
                            messages_count=len(messages_for_ai),
                            search_mode=search_mode,
                        )

                        # Create and track AI task
                        ai_task = asyncio.create_task(
                            _run_ai_task(messages_for_ai)
                        )
                        manager.active_ai_tasks[session_id] = ai_task

                elif ws_message.type == "start_search":
                    # Handle explicit search command for dialog_extraction mode
                    if search_mode == "dialog_extraction":
                        from app.services.dialog_extraction import dialog_extraction_service
                        from app.api.utils import format_ai_message
                        
                        # Perform search with accumulated characteristics
                        product_cards, search_time, vector_score, bm25_score = (
                            await dialog_extraction_service.perform_search(session_id)
                        )
                        
                        # Convert product_cards to serializable dicts
                        product_cards_out = None
                        if product_cards:
                            product_cards_out = [
                                pc.model_dump() if hasattr(pc, "model_dump") else pc
                                for pc in product_cards
                            ]
                        
                        # Get metrics
                        metrics = {}
                        if search_time is not None:
                            metrics["search_time"] = search_time
                        if vector_score is not None:
                            metrics["vector_score"] = vector_score
                        if bm25_score is not None:
                            metrics["bm25_score"] = bm25_score
                        
                        # Format response
                        response_text = "Результаты поиска по введенным параметрам:"
                        if not product_cards:
                            response_text = "К сожалению, по Вашему запросу ничего не найдено.\nПопробуйте переформулировать запрос."
                        
                        msg = format_ai_message(
                            response_text, session_id, product_cards_out, None, metrics=metrics
                        )
                        await send_session_message(session_id, msg)
                    else:
                        await send_session_error(
                            session_id, "start_search command only available in dialog_extraction mode"
                        )

                elif ws_message.type == "reconnect":
                    # Keep existing AI tasks running across reconnects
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
                # FastAPI WebSocket doesn't have ping() method, use text message instead
                try:
                    if websocket.client_state == WebSocketState.CONNECTED:
                        await websocket.send_text("__ping__")
                        logger.debug(
                            "Sent ping to check connection",
                            session_id=session_id,
                        )
                        # Continue loop to wait for __pong__ response
                        continue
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
                    await send_session_error(
                        session_id, f"Message processing error: {str(e)}"
                    )
                except Exception:
                    logger.error(
                        "Failed to send error message, breaking connection",
                        session_id=session_id,
                    )
                    break

    finally:
        manager.disconnect(connection_id, session_id)
        logger.info("WebSocket disconnected", session_id=session_id)


async def websocket_endpoint(
    websocket: WebSocket, session_id: str, db: AsyncSession = Depends(get_db)
):
    """
    WebSocket endpoint for chat functionality (with FastAPI dependencies)
    """
    await websocket_handler(websocket, session_id, db)
