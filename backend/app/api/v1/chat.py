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

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/sessions", response_model=ChatSessionResponse)
async def create_chat_session(
    session_data: ChatSessionCreate, db: AsyncSession = Depends(get_db)
):
    """
    Create a new chat session

    Args:
        session_data: Session creation data
        db: Database session

    Returns:
        ChatSessionResponse: Created session data
    """
    try:
        session = await chat_service.create_session(db, session_data)
        return session
    except Exception as e:
        logger.error("Failed to create chat session", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create chat session: {str(e)}",
        )


@router.get("/sessions/{session_id}", response_model=ChatSessionResponse)
async def get_chat_session(
    session_id: str, db: AsyncSession = Depends(get_db)
):
    """
    Get chat session by ID

    Args:
        session_id: Session identifier
        db: Database session

    Returns:
        ChatSessionResponse: Session data
    """
    try:
        session = await chat_service.get_session_by_session_id(db, session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Chat session not found: {session_id}",
            )
        return session
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to get chat session", session_id=session_id, error=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get chat session: {str(e)}",
        )


@router.post(
    "/sessions/{session_id}/history", response_model=ChatHistoryResponse
)
async def get_chat_history(
    session_id: str,
    history_request: ChatHistoryRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Get chat history for a session

    Args:
        session_id: Session identifier
        history_request: History request parameters
        db: Database session

    Returns:
        ChatHistoryResponse: Chat history data
    """
    try:
        if history_request.session_id != session_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Session ID mismatch",
            )

        history = await chat_service.get_chat_history(
            db,
            session_id,
            limit=history_request.limit,
            offset=history_request.offset,
        )
        return history
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to get chat history", session_id=session_id, error=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get chat history: {str(e)}",
        )


@router.get("/health")
async def health_check():
    """
    Health check endpoint

    Returns:
        dict: Health status
    """
    return {"status": "healthy", "service": "chat-api"}


@router.get("/health/yandex")
async def yandex_health_check():
    """Check YandexGPT API health"""
    yandex_gpt_service = AIService()
    try:
        # Simple test request
        test_messages = [{"role": "user", "text": "Привет"}]
        response = await yandex_gpt_service.generate_response(test_messages)
        return {
            "status": "healthy",
            "service": "yandex_gpt",
            "response_length": len(response),
        }
    except Exception as e:
        logger.error("YandexGPT health check failed", error=str(e))
        return {
            "status": "unhealthy",
            "service": "yandex_gpt",
            "error": str(e),
        }


# WebSocket endpoint
@router.websocket("/ws/{session_id}")
async def websocket_chat(
    websocket: WebSocket, session_id: str, db: AsyncSession = Depends(get_db)
):
    """WebSocket endpoint for chat functionality"""
    await websocket_handler(websocket, session_id, db)


# Health check endpoint
@router.get("/health")
async def health_check():
    """Global health check endpoint"""
    return {
        "status": "healthy",
        "service": settings.global_.project_name,
        "version": settings.api.version,
    }


# Root endpoint with basic info
@router.get("/", response_class=HTMLResponse)
async def root():
    """Root endpoint with API information"""
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>{settings.global_.project_name}</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 40px; }}
            .container {{ max-width: 600px; margin: 0 auto; }}
            .header {{ text-align: center; color: #333; }}
            .info {{ background: #f5f5f5; padding: 20px; border-radius: 8px; }}
            .endpoints {{ margin-top: 20px; }}
            .endpoint {{ background: white; padding: 10px; margin: 5px 0; border-radius: 4px; }}
            .method {{ color: #2c3e50; font-weight: bold; }}
            .url {{ color: #27ae60; font-family: monospace; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1 class="header">{settings.global_.project_name}</h1>
            <div class="info">
                <h3>API Version: {settings.api.version}</h3>
                <p>Backend for AI-powered chat widget for e-commerce websites.</p>
                
                <div class="endpoints">
                    <h4>Available Endpoints:</h4>
                    
                    <div class="endpoint">
                        <span class="method">GET</span>
                        <span class="url">/api/{settings.api.version}/docs</span>
                        - Interactive API Documentation
                    </div>
                    
                    <div class="endpoint">
                        <span class="method">WebSocket</span>
                        <span class="url">/ws/{{session_id}}</span>
                        - Real-time chat connection
                    </div>
                    
                    <div class="endpoint">
                        <span class="method">POST</span>
                        <span class="url">/api/{settings.api.version}/chat/sessions</span>
                        - Create chat session
                    </div>
                    
                    <div class="endpoint">
                        <span class="method">GET</span>
                        <span class="url">/api/{settings.api.version}/chat/sessions/{{id}}</span>
                        - Get chat session
                    </div>
                    
                    <div class="endpoint">
                        <span class="method">GET</span>
                        <span class="url">/health</span>
                        - Health check
                    </div>
                </div>
                
                <h4>Features:</h4>
                <ul>
                    <li>WebSocket-based real-time chat</li>
                    <li>YandexGPT AI integration</li>
                    <li>Message streaming</li>
                    <li>Session management</li>
                    <li>Chat history</li>
                    <li>CORS enabled</li>
                </ul>
            </div>
        </div>
    </body>
    </html>
    """
    return html_content
