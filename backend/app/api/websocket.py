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
            logger.info(
                "Starting _run_ai_task",
                session_id=session_id,
                search_mode=search_mode,
                messages_count=len(messages_for_ai),
            )
            print(f"[WEBSOCKET] _run_ai_task started for session {session_id}, search_mode={search_mode}")
            
            # Load prompts via existing provider
            from app.services.prompts.prompts import get_prompts

            prompts: PromptFile = await get_prompts()
            logger.debug("Prompts loaded", session_id=session_id)
            print(f"[WEBSOCKET] Prompts loaded")

            logger.info("Calling generate_and_persist_ai", session_id=session_id)
            print(f"[WEBSOCKET] Calling generate_and_persist_ai...")
            payload = await generate_and_persist_ai(
                db, session_id, messages_for_ai, prompts, mysql_db_provider(),
                search_mode=search_mode
            )
            logger.info("generate_and_persist_ai completed", session_id=session_id)
            print(f"[WEBSOCKET] generate_and_persist_ai completed")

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
            # Ограничиваем количество карточек для предотвращения зависания frontend
            MAX_PRODUCT_CARDS = 20  # Максимальное количество карточек для отправки
            product_cards_out = None
            if product_cards:
                if len(product_cards) > MAX_PRODUCT_CARDS:
                    logger.warning(
                        f"Limiting product cards from {len(product_cards)} to {MAX_PRODUCT_CARDS}",
                        session_id=session_id,
                        original_count=len(product_cards),
                    )
                    product_cards = product_cards[:MAX_PRODUCT_CARDS]
                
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
            
            # Explicitly import format_ai_message to ensure it's available in this scope
            from app.api.utils import format_ai_message as format_msg
            
            logger.info(
                "Formatting AI message",
                session_id=session_id,
                text_length=len(ai_text) if ai_text else 0,
                product_cards_count=len(product_cards_out) if product_cards_out else 0,
            )
            print(f"[WEBSOCKET] Formatting message: text_length={len(ai_text) if ai_text else 0}, cards={len(product_cards_out) if product_cards_out else 0}")
            
            msg = format_msg(
                ai_text, session_id, product_cards_out, navigation, metrics=metrics
            )
            
            logger.info("Sending AI response message", session_id=session_id)
            print(f"[WEBSOCKET] Sending message to session {session_id}...")
            await send_session_message(session_id, msg)
            logger.info("AI response message sent successfully", session_id=session_id)
            print(f"[WEBSOCKET] Message sent successfully\n")

        except asyncio.CancelledError:
            logger.info("AI generation cancelled", session_id=session_id)
            print(f"[WEBSOCKET] AI generation cancelled for session {session_id}")
        except asyncio.TimeoutError:
            logger.error("AI response timed out", session_id=session_id)
            print(f"[WEBSOCKET] AI response timed out for session {session_id}")
            await send_session_error(session_id, "AI response timed out")
        except Exception as e:
            logger.error(
                "AI generation error",
                session_id=session_id,
                error=str(e),
                error_type=type(e).__name__,
                exc_info=True,
            )
            print(f"[WEBSOCKET] AI generation error for session {session_id}: {type(e).__name__}: {str(e)}")
            import traceback
            traceback.print_exc()
            await send_session_error(
                session_id, f"AI generation error: {str(e)}"
            )
        finally:
            # Use manager method to cancel/populate task
            manager.active_ai_tasks.pop(session_id, None)

    try:
        # Create or reuse session
        try:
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
        except Exception as e:
            logger.warning(
                "Failed to create session (may already exist)",
                session_id=session_id,
                error=str(e),
            )
            # Continue anyway - session may already exist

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
                    parsed_data = json.loads(data)
                    ws_message = WebSocketMessage(**parsed_data)
                    
                    # Логируем только важные сообщения, служебные сообщения логируем минимально
                    message_type = ws_message.type
                    
                    # Служебные типы сообщений, которые не содержат content
                    service_message_types = {"user_activity", "ping", "pong", "reconnect"}
                    
                    if message_type in service_message_types:
                        # Для служебных сообщений - минимальное логирование
                        logger.debug(
                            f"Received service message: {message_type}",
                            session_id=session_id,
                            message_type=message_type,
                        )
                    else:
                        # Для обычных сообщений - полное логирование
                        print(f"\n[WEBSOCKET] Parsed message data: {parsed_data}")
                        print(f"[WEBSOCKET] Message type: {message_type}")
                        print(f"[WEBSOCKET] Message content: {ws_message.content[:100] if ws_message.content else '(empty)'}")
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
                except Exception as e:
                    logger.error(
                        "Error parsing WebSocket message",
                        session_id=session_id,
                        data=data[:200],
                        error=str(e),
                        exc_info=True,
                    )
                    await send_session_error(
                        session_id, f"Error parsing message: {str(e)}"
                    )
                    continue

                # Обрабатываем служебные сообщения отдельно
                if message_type in service_message_types:
                    # Для user_activity - просто игнорируем (это служебное сообщение для отслеживания активности)
                    if message_type == "user_activity":
                        # Можно добавить логику отслеживания активности пользователя, если нужно
                        continue
                    # Для других служебных сообщений - уже обработаны выше
                    continue

                if ws_message.type == "user_message" and ws_message.content:
                    # DEBUG: Print mode detection
                    print(f"\n[WEBSOCKET] Received user message")
                    print(f"[WEBSOCKET] Session ID: {session_id}")
                    print(f"[WEBSOCKET] Session ends with '_vector': {session_id.endswith('_vector')}")
                    print(f"[WEBSOCKET] Session ends with '_mysql': {session_id.endswith('_mysql')}")
                    print(f"[WEBSOCKET] Detected search_mode: {search_mode}")
                    print(f"[WEBSOCKET] Message content: {ws_message.content[:100]}")
                    
                    logger.info(
                        "Received user message",
                        session_id=session_id,
                        content_length=len(ws_message.content),
                        search_mode=search_mode,
                    )

                    # Handle dialog_extraction mode differently
                    if search_mode == "dialog_extraction":
                        # Check for clear_context command BEFORE saving to history
                        # НО: если есть pending_new_search_message, это подтверждение, а не явная команда
                        if ws_message.content.strip() == "/clear_context":
                            print(f"[WEBSOCKET] Received clear_context command for session {session_id}")
                            from app.services.dialog_extraction import dialog_extraction_service
                            
                            # Проверяем, есть ли pending_new_search_message (подтверждение очистки)
                            context = dialog_extraction_service.get_context(session_id)
                            if context.pending_new_search_message:
                                # Это подтверждение очистки - передаем в process_message для обработки
                                print(f"[WEBSOCKET] /clear_context is a confirmation, not explicit clear (pending message exists)")
                                # Продолжаем обработку через process_message
                            else:
                                # Явная очистка контекста через /clear_context - передаем explicit_clear=True
                                # Это полностью очищает контекст и игнорирует предыдущую историю
                                # При явной очистке НЕ сохраняем и НЕ обрабатываем предыдущие сообщения
                                dialog_extraction_service.clear_context(session_id, explicit_clear=True)
                                print(f"[WEBSOCKET] Context explicitly cleared for session {session_id}")
                                
                                # Отправляем подтверждение очистки
                                from app.api.utils import format_ai_message
                                confirmation_msg = format_ai_message(
                                    "✅ Контекст очищен. Можете начать новый поиск.",
                                    session_id,
                                    None,
                                    None,
                                    metrics={},
                                )
                                await send_session_message(session_id, confirmation_msg)
                                print(f"[WEBSOCKET] Clear context confirmation sent\n")
                                continue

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
                        
                        print(f"[WEBSOCKET] ✅ Entering dialog_extraction mode handler")
                        # DEBUG: Print to console for immediate visibility
                        print(f"\n{'='*80}")
                        print(f"[DIALOG_EXTRACTION] Processing message for session: {session_id}")
                        print(f"[DIALOG_EXTRACTION] Message content: {ws_message.content}")
                        print(f"{'='*80}\n")
                        
                        logger.info(
                            "Processing dialog_extraction message",
                            session_id=session_id,
                            message_content=ws_message.content[:100],
                        )
                        
                        from app.services.dialog_extraction import dialog_extraction_service
                        
                        # Process message through dialog extraction service
                        print(f"[DIALOG_EXTRACTION] Calling process_message...")
                        result = await dialog_extraction_service.process_message(
                            session_id, ws_message.content
                        )
                        print(f"[DIALOG_EXTRACTION] process_message returned: {type(result)}")
                        print(f"[DIALOG_EXTRACTION] Result keys: {list(result.keys()) if isinstance(result, dict) else 'NOT A DICT'}")
                        print(f"[DIALOG_EXTRACTION] Result type: {result.get('type') if isinstance(result, dict) else 'N/A'}")
                        print(f"[DIALOG_EXTRACTION] Has message: {bool(result.get('message')) if isinstance(result, dict) else False}")
                        print(f"[DIALOG_EXTRACTION] Has question: {bool(result.get('question')) if isinstance(result, dict) else False}")
                        if isinstance(result, dict) and result.get('message'):
                            print(f"[DIALOG_EXTRACTION] Message preview: {result.get('message')[:100]}")
                        if isinstance(result, dict) and result.get('question'):
                            print(f"[DIALOG_EXTRACTION] Question preview: {result.get('question')[:100]}")
                        
                        # Log result for debugging
                        logger.info(
                            "Dialog extraction result",
                            session_id=session_id,
                            result_type=result.get("type") if isinstance(result, dict) else str(type(result)),
                            has_message=bool(result.get("message")) if isinstance(result, dict) else False,
                            message_length=len(result.get("message", "")) if isinstance(result, dict) else 0,
                            result_keys=list(result.keys()) if isinstance(result, dict) else None,
                        )
                        
                        # Format and send response
                        from app.api.utils import format_dialog_extraction_message
                        print(f"[DIALOG_EXTRACTION] Formatting message...")
                        msg = format_dialog_extraction_message(
                            result, session_id
                        )
                        print(f"[DIALOG_EXTRACTION] Formatted message type: {msg.type}")
                        print(f"[DIALOG_EXTRACTION] Formatted message content length: {len(msg.content)}")
                        print(f"[DIALOG_EXTRACTION] Formatted message content: {msg.content[:200] if msg.content else 'EMPTY'}")
                        
                        # Log formatted message
                        logger.info(
                            "Formatted dialog extraction message",
                            session_id=session_id,
                            msg_type=msg.type,
                            content_length=len(msg.content),
                            has_content=bool(msg.content),
                            content_preview=msg.content[:100] if msg.content else None,
                            show_search_button=msg.message_metadata.get("show_search_button") if msg.message_metadata else False,
                            has_extracted_fields=bool(msg.message_metadata.get("extracted_fields")) if msg.message_metadata else False,
                            extracted_fields_keys=list(msg.message_metadata.get("extracted_fields", {}).keys()) if msg.message_metadata and msg.message_metadata.get("extracted_fields") else [],
                            dialog_extraction_type=msg.message_metadata.get("dialog_extraction_type") if msg.message_metadata else None,
                        )
                        
                        print(f"[DIALOG_EXTRACTION] Sending message to session...")
                        await send_session_message(session_id, msg)
                        print(f"[DIALOG_EXTRACTION] Message sent successfully\n")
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
                    print(f"\n[WEBSOCKET] Received start_search command")
                    print(f"[WEBSOCKET] Session ID: {session_id}")
                    print(f"[WEBSOCKET] Search mode: {search_mode}")
                    
                    logger.info(
                        "Received start_search command",
                        session_id=session_id,
                        search_mode=search_mode,
                    )
                    
                    if search_mode == "dialog_extraction":
                        from app.services.dialog_extraction import dialog_extraction_service
                        from app.api.utils import format_ai_message
                        
                        # Send "Search started" message first
                        print(f"[WEBSOCKET] Sending 'Search started' message...")
                        search_started_msg = format_ai_message(
                            "🔍 Начинаю поиск товаров по введенным параметрам...",
                            session_id,
                            None,
                            None,
                            metrics={},
                        )
                        await send_session_message(session_id, search_started_msg)
                        
                        # Perform search with accumulated characteristics
                        print(f"[WEBSOCKET] Calling perform_search...")
                        logger.info("Starting hybrid search", session_id=session_id)
                        # Передаем mysql_db_provider как функцию (без вызова), так как perform_search вызовет её сам
                        product_cards, search_time, vector_score, bm25_score, warning_message = (
                            await dialog_extraction_service.perform_search(session_id, limit=4, mysql_db_provider=mysql_db_provider)
                        )
                        print(f"[WEBSOCKET] perform_search completed")
                        print(f"[WEBSOCKET] Found {len(product_cards) if product_cards else 0} products")
                        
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
                        print(f"[WEBSOCKET] Formatting search results...")
                        
                        # Формируем текст сообщения
                        if warning_message:
                            # Если есть предупреждение - используем его как основной текст
                            response_text = warning_message
                        else:
                            # Обычное сообщение
                            response_text = "Результаты поиска по введенным параметрам:"
                            # Убрано сообщение "ничего не найдено" - если товаров нет, просто показываем пустой список
                        
                        print(f"[WEBSOCKET] Response text: {response_text[:100]}")
                        if warning_message:
                            print(f"[WEBSOCKET] Warning message: {warning_message}")
                        print(f"[WEBSOCKET] Product cards count: {len(product_cards_out) if product_cards_out else 0}")
                        print(f"[WEBSOCKET] Metrics: {metrics}")
                        
                        # Логируем информацию о найденных товарах
                        if product_cards_out:
                            print(f"[WEBSOCKET] Found products:")
                            for idx, card in enumerate(product_cards_out[:5], 1):  # Показываем первые 5
                                print(f"  {idx}. ID={card.get('id')}, Name='{card.get('name', '')[:50]}', Price={card.get('price', 0)}, Category='{card.get('category', '')}'")
                            if len(product_cards_out) > 5:
                                print(f"  ... and {len(product_cards_out) - 5} more products")
                            
                            logger.info(
                                "Search results details",
                                session_id=session_id,
                                products_count=len(product_cards_out),
                                first_products=[
                                    {
                                        "id": card.get("id"),
                                        "name": card.get("name", "")[:100],
                                        "price": card.get("price"),
                                        "category": card.get("category", ""),
                                    }
                                    for card in product_cards_out[:5]
                                ],
                            )
                        
                        msg = format_ai_message(
                            response_text, session_id, product_cards_out, None, metrics=metrics
                        )
                        
                        print(f"[WEBSOCKET] Sending search results message...")
                        logger.info(
                            "Sending search results",
                            session_id=session_id,
                            products_count=len(product_cards_out) if product_cards_out else 0,
                            has_metrics=bool(metrics),
                        )
                        
                        await send_session_message(session_id, msg)
                        print(f"[WEBSOCKET] Search results sent successfully\n")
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
