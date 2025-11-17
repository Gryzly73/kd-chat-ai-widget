"""
Image analysis API endpoints.
"""

import asyncio
import tempfile
from contextlib import suppress
from typing import Any, Dict
from uuid import uuid4

from app.api.utils import format_ai_message, send_session_message
from app.api.ws_connection_manager import manager
from app.core.logging import get_logger
from app.database.connection import acquire_background_db_session, get_db
from app.database.mysql_connection import get_mysql_db
from app.schemas.chat import ChatMessageCreate, ProductCard, WebSocketMessage
from app.schemas.image import ImageAnalysisResponse
from app.services.chat import chat_service
from app.services.image_analysis.image_service import image_service
from app.services.image_product_search_service import (
    ImageProductSearchResult,
    image_product_search_service,
)
from asyncpg.exceptions import ConnectionDoesNotExistError, PostgresError
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DisconnectionError
from sqlalchemy.exc import TimeoutError as SQLTimeoutError
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)

router = APIRouter(prefix="/image", tags=["image"])


@router.post("/cancel/{job_id}")
async def cancel_image_job(job_id: str):
    """Cancel background image job by job_id."""
    task = manager.active_ai_tasks.pop(job_id, None)
    if not task:
        raise HTTPException(status_code=404, detail="Job not found")
    task.cancel()
    return {"job_id": job_id, "status": "cancelled"}


@router.post("/analyze", response_model=ImageAnalysisResponse)
async def analyze_image(
    image: UploadFile = File(..., description="Image file to analyze"),
    prompt: str = Form(
        default="Объясните, что изображено на фотографии, перечислите все предметы и опишите все детали.",
        description="Analysis prompt",
    ),
    session_id: str = Form(default=None, description="Chat session ID"),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Analyze uploaded image using VLM model.

    Args:
        image: Image file (jpg, png, etc.)
        prompt: Analysis prompt in Russian
        session_id: Optional chat session ID

    Returns:
        Dict containing AI-generated image description
    """
    if not image.filename:
        raise HTTPException(status_code=400, detail="No image file provided")

    # Validate file type
    allowed_types = [
        "image/jpeg",
        "image/jpg",
        "image/png",
        "image/gif",
        "image/bmp",
        "image/webp",
    ]

    if image.content_type not in allowed_types:
        logger.warning(
            f"Unsupported image type: {image.content_type}, "
            f"filename: {image.filename}"
        )
        # Don't raise error, let the service handle it

    try:
        # Read image data
        image_data = await image.read()

        if len(image_data) == 0:
            raise HTTPException(status_code=400, detail="Empty image file")

        # ToDo: Add file size optimization (resize image if it's too large)
        # Check file size (limit to 10MB)
        max_size = 10 * 1024 * 1024  # 10MB
        if len(image_data) > max_size:
            raise HTTPException(
                status_code=400,
                detail=f"Image file too large. Max size: {max_size // (1024*1024)}MB",
            )

        logger.info(
            f"Scheduling background image analysis for file: {image.filename}, "
            f"type: {image.content_type}, size: {len(image_data)} bytes"
        )

        # If session_id provided, persist a user message indicating file was sent
        if session_id:
            try:
                user_msg = ChatMessageCreate(
                    message_type="user",
                    content=f"Отправлен файл {image.filename}",
                    message_metadata={"file_name": image.filename},
                )
                await chat_service.add_message(db, session_id, user_msg)
            except Exception as e:
                logger.warning(
                    f"Failed to persist user file message: {e}",
                    session_id=session_id,
                )

        # Create job id and schedule background task
        job_id = str(uuid4())

        async def _background_image_job(job_id: str):
            try:
                # Process image (this will create a temp file internally)
                description = await image_service.process_uploaded_image(
                    image_data=image_data,
                    filename=image.filename,
                    prompt=prompt,
                    session_id=session_id,
                )

                logger.info(
                    f"Background image analysis completed, job_id={job_id}, desc_len=%s",
                    len(description),
                )

                # Persist assistant message using a fresh DB session
                if session_id:
                    bg_db = None
                    try:
                        bg_db = await acquire_background_db_session()
                        assistant_msg = ChatMessageCreate(
                            message_type="assistant",
                            content=description,
                            message_metadata={"generated_by": "image_vlm"},
                        )
                        await chat_service.add_message(
                            bg_db, session_id, assistant_msg
                        )
                    except (
                        DisconnectionError,
                        ConnectionDoesNotExistError,
                        PostgresError,
                    ) as e:
                        if bg_db and bg_db.in_transaction():
                            with suppress(Exception):
                                await bg_db.rollback()
                        logger.error(
                            "Database connection error while persisting assistant image message",
                            job_id=job_id,
                            session_id=session_id,
                            error=str(e),
                        )
                    except SQLTimeoutError as e:
                        if bg_db and bg_db.in_transaction():
                            with suppress(Exception):
                                await bg_db.rollback()
                        logger.error(
                            "Database timeout while persisting assistant image message",
                            job_id=job_id,
                            session_id=session_id,
                            error=str(e),
                        )
                    except Exception as e:
                        if bg_db and bg_db.in_transaction():
                            with suppress(Exception):
                                await bg_db.rollback()
                        logger.warning(
                            "Failed to persist assistant image message in bg job",
                            job_id=job_id,
                            session_id=session_id,
                            error=str(e),
                        )
                    finally:
                        if bg_db:
                            with suppress(Exception):
                                await bg_db.close()

                # Push result to client via WebSocket if session present
                if session_id:
                    try:
                        msg = format_ai_message(description, session_id)
                        await send_session_message(session_id, msg)
                    except Exception as e:
                        logger.warning(
                            f"Failed to send session message for bg job: {e}",
                            job_id=job_id,
                            session_id=session_id,
                        )

            except asyncio.CancelledError:
                logger.info(
                    "Background image analysis cancelled",
                    job_id=job_id,
                    session_id=session_id,
                )
                raise
            except Exception as e:
                logger.exception(
                    "Background image analysis failed",
                    job_id=job_id,
                    error=str(e),
                )
            finally:
                # Ensure task is removed from manager when done
                try:
                    manager.active_ai_tasks.pop(job_id, None)
                except Exception:
                    pass

        task = asyncio.create_task(_background_image_job(job_id))
        # Register task in manager for potential cancellation
        manager.active_ai_tasks[job_id] = task

        # Return accepted with job_id; client will receive assistant result via WebSocket when ready
        return JSONResponse(
            status_code=202, content={"status": "accepted", "job_id": job_id}
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error scheduling image analysis: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Image analysis scheduling failed: {str(e)}",
        )


@router.post("/product-search")
async def search_products_by_image(
    image: UploadFile = File(
        ..., description="Image file to analyze for product search"
    ),
    session_id: str = Form(default=None, description="Chat session ID"),
    db: AsyncSession = Depends(get_db),
    mysql_db: AsyncSession = Depends(get_mysql_db),
) -> Dict[str, Any]:
    """
    Search for products based on image analysis using VLM.

    Args:
        image: Image file (jpg, png, etc.) containing furniture or interior items
        session_id: Optional chat session ID for WebSocket communication
        db: PostgreSQL database session
        mysql_db: MySQL database session for product search

    Returns:
        Dict containing search status and job_id
    """
    if not image.filename:
        raise HTTPException(status_code=400, detail="No image file provided")

    # Validate file type
    allowed_types = [
        "image/jpeg",
        "image/jpg",
        "image/png",
        "image/gif",
        "image/bmp",
        "image/webp",
    ]

    if image.content_type not in allowed_types:
        logger.warning(
            f"Unsupported image type: {image.content_type}, "
            f"filename: {image.filename}"
        )

    try:
        # Read image data
        image_data = await image.read()

        if len(image_data) == 0:
            raise HTTPException(status_code=400, detail="Empty image file")

        # Check file size (limit to 10MB)
        max_size = 10 * 1024 * 1024  # 10MB
        if len(image_data) > max_size:
            raise HTTPException(
                status_code=400,
                detail=f"Image file too large. Max size: {max_size // (1024*1024)}MB",
            )

        logger.info(
            f"Scheduling background product search for file: {image.filename}, "
            f"type: {image.content_type}, size: {len(image_data)} bytes"
        )

        # If session_id provided, persist a user message indicating file was sent
        if session_id:
            try:
                user_msg = ChatMessageCreate(
                    message_type="user",
                    content=f"Поиск товаров по изображению: {image.filename}",
                    message_metadata={
                        "file_name": image.filename,
                        "action": "product_search",
                    },
                )
                await chat_service.add_message(db, session_id, user_msg)
            except Exception as e:
                logger.warning(
                    f"Failed to persist user product search message: {e}",
                    session_id=session_id,
                )

        # Create job id and schedule background task
        job_id = str(uuid4())

        async def _background_product_search_job(job_id: str):
            try:
                logger.info(
                    f"Processing product search for image: {image.filename}"
                )

                result: ImageProductSearchResult = (
                    await image_product_search_service.search_products(
                        image_data=image_data,
                        filename=image.filename or "",
                        session_id=session_id,
                    )
                )

                message = result.message
                product_cards = result.product_cards
                search_metadata = result.metadata
                metadata = {
                    "generated_by": "product_search_vlm",
                    "products_found": len(product_cards),
                }
                if isinstance(search_metadata, dict):
                    metadata.update(search_metadata)

                logger.info(
                    "Product search completed, job_id=%s, found %s products",
                    job_id,
                    len(product_cards),
                )

                # Persist assistant message using a fresh DB session
                if session_id:
                    bg_db = None
                    try:
                        bg_db = await acquire_background_db_session()
                        assistant_msg = ChatMessageCreate(
                            message_type="assistant",
                            content=message,
                            message_metadata=metadata,
                        )
                        await chat_service.add_message(
                            bg_db, session_id, assistant_msg
                        )
                    except (
                        DisconnectionError,
                        ConnectionDoesNotExistError,
                        PostgresError,
                    ) as e:
                        if bg_db and bg_db.in_transaction():
                            with suppress(Exception):
                                await bg_db.rollback()
                        logger.error(
                            "Database connection error while persisting product search message",
                            job_id=job_id,
                            session_id=session_id,
                            error=str(e),
                        )
                    except SQLTimeoutError as e:
                        if bg_db and bg_db.in_transaction():
                            with suppress(Exception):
                                await bg_db.rollback()
                        logger.error(
                            "Database timeout while persisting product search message",
                            job_id=job_id,
                            session_id=session_id,
                            error=str(e),
                        )
                    except Exception as e:
                        if bg_db and bg_db.in_transaction():
                            with suppress(Exception):
                                await bg_db.rollback()
                        logger.warning(
                            "Failed to persist assistant product search message",
                            job_id=job_id,
                            session_id=session_id,
                            error=str(e),
                        )
                    finally:
                        if bg_db:
                            with suppress(Exception):
                                await bg_db.close()

                # Send results via WebSocket if session present
                if session_id:
                    try:
                        ws_message = WebSocketMessage(
                            type="ai_response",
                            content=message,
                            session_id=session_id,
                            product_cards=product_cards,
                            message_metadata=metadata,
                        )
                        # Передаём Pydantic-модель в send_session_message (он сам сериализует)
                        await send_session_message(session_id, ws_message)
                    except Exception as e:
                        logger.warning(
                            f"Failed to send product search results via WebSocket: {e}",
                            job_id=job_id,
                            session_id=session_id,
                        )

            except asyncio.CancelledError:
                logger.info(
                    "Background product search cancelled",
                    job_id=job_id,
                    session_id=session_id,
                )
                raise
            except Exception as e:
                logger.exception(
                    "Background product search failed",
                    job_id=job_id,
                    error=str(e),
                )

                # Send error message via WebSocket
                if session_id:
                    try:
                        error_message = f"Ошибка при поиске товаров по изображению: {str(e)}"
                        ws_message = WebSocketMessage(
                            type="error",
                            content=error_message,
                            session_id=session_id,
                            error=str(e),
                        )
                        await send_session_message(session_id, ws_message)
                    except Exception:
                        pass
            finally:
                # Ensure task is removed from manager when done
                try:
                    manager.active_ai_tasks.pop(job_id, None)
                except Exception:
                    pass

        task = asyncio.create_task(_background_product_search_job(job_id))
        # Register task in manager for potential cancellation
        manager.active_ai_tasks[job_id] = task

        # Return accepted with job_id; client will receive results via WebSocket when ready
        return JSONResponse(
            status_code=202,
            content={
                "status": "accepted",
                "job_id": job_id,
                "message": "Поиск товаров по изображению запущен",
            },
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error scheduling product search: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Product search scheduling failed: {str(e)}",
        )
