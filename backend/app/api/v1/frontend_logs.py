"""
REST API endpoint for receiving frontend logs
"""

from fastapi import APIRouter, Request
from pydantic import BaseModel
from typing import Dict, Any, Optional

from app.core.logging import get_logger

logger = get_logger("app.api.frontend_logs")

router = APIRouter(prefix="/frontend-logs", tags=["frontend"])


class FrontendLogEntry(BaseModel):
    """Frontend log entry model"""
    level: str
    message: str
    data: Optional[Dict[str, Any]] = None
    timestamp: Optional[str] = None
    session_id: Optional[str] = None


@router.post("/")
async def receive_frontend_log(request: Request, log_entry: FrontendLogEntry):
    """
    Receive and log frontend log entries
    """
    try:
        # Get client IP
        client_ip = request.client.host if request.client else "unknown"
        
        # Log with appropriate level
        log_data = {
            "client_ip": client_ip,
            "session_id": log_entry.session_id,
            "timestamp": log_entry.timestamp,
            "data": log_entry.data,
        }
        
        if log_entry.level.upper() == "ERROR":
            logger.error(log_entry.message, **log_data)
        elif log_entry.level.upper() == "WARN" or log_entry.level.upper() == "WARNING":
            logger.warning(log_entry.message, **log_data)
        elif log_entry.level.upper() == "INFO":
            logger.info(log_entry.message, **log_data)
        elif log_entry.level.upper() == "DEBUG":
            logger.debug(log_entry.message, **log_data)
        else:
            logger.info(log_entry.message, **log_data)
        
        return {"status": "ok", "received": True}
    except Exception as e:
        logger.error(f"Error processing frontend log: {e}", exc_info=True)
        return {"status": "error", "error": str(e)}

