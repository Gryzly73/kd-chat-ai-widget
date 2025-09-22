"""
API endpoints for WebSocket functionality
"""

from fastapi import APIRouter, Depends, WebSocket
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.websocket import websocket_handler
from app.core.logging import get_logger
from app.database.connection import get_db

logger = get_logger(__name__)

router = APIRouter(tags=["ws"])


# WebSocket endpoint
@router.websocket("/ws/{session_id}")
async def websocket_chat(
    websocket: WebSocket, session_id: str, db: AsyncSession = Depends(get_db)
):
    """WebSocket endpoint for chat functionality"""
    await websocket_handler(websocket, session_id, db)
