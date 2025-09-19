"""
REST API endpoints for chat functionality
"""

from fastapi import APIRouter, Depends, HTTPException, WebSocket, status
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.websocket import websocket_handler
from app.core.config import settings
from app.core.logging import get_logger
from app.database.connection import get_db
from app.schemas.chat import (
    ChatHistoryRequest,
    ChatHistoryResponse,
    ChatSessionCreate,
    ChatSessionResponse,
)
from app.services.ai_service import AIService
from app.services.chat import chat_service

logger = get_logger(__name__)

router = APIRouter(tags=["ws"])


# WebSocket endpoint
@router.websocket("/ws/{session_id}")
async def websocket_chat(
    websocket: WebSocket, session_id: str, db: AsyncSession = Depends(get_db)
):
    """WebSocket endpoint for chat functionality"""
    await websocket_handler(websocket, session_id, db)
