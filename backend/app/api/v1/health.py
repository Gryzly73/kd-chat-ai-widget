"""
REST API endpoints for health functionality
"""

from fastapi import APIRouter

from app.core.config import settings
from app.core.logging import get_logger
from app.database.connection import engine
from app.database.mysql_connection import mysql_engine
from app.services.ai_service import AIService

logger = get_logger(__name__)

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/yandex")
async def yandex_health_check():
    """Check YandexGPT API health"""
    yandex_gpt_service = AIService()
    try:
        from app.services.prompts.prompts import get_prompts

        prompts = await get_prompts()
        test_messages = [{"role": "user", "text": "Привет"}]
        prompt = prompts.base_prompt

        response = await yandex_gpt_service.generate_response(
            test_messages, prompt
        )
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


@router.get("/database")
async def database_health_check():
    """Check database connection and pool status"""
    try:
        # PostgreSQL pool status
        pg_pool = engine.pool
        pg_status = {
            "size": pg_pool.size(),
            "checked_in": pg_pool.checkedin(),
            "checked_out": pg_pool.checkedout(),
            "overflow": pg_pool.overflow(),
            "invalid": pg_pool.invalid(),
        }

        # MySQL pool status
        mysql_pool = mysql_engine.pool
        mysql_status = {
            "size": mysql_pool.size(),
            "checked_in": mysql_pool.checkedin(),
            "checked_out": mysql_pool.checkedout(),
            "overflow": mysql_pool.overflow(),
            "invalid": mysql_pool.invalid(),
        }

        # Test connections
        async with engine.connect() as conn:
            await conn.execute("SELECT 1")

        async with mysql_engine.connect() as conn:
            await conn.execute("SELECT 1")

        return {
            "status": "healthy",
            "postgresql": {
                "status": "connected",
                "pool": pg_status,
                "url": f"postgresql://{settings.db.host}:{settings.db.port}/{settings.db.db}",
            },
            "mysql": {
                "status": "connected",
                "pool": mysql_status,
                "url": f"mysql://{settings.products_db.host}:{settings.products_db.port}/{settings.products_db.db}",
            },
        }

    except Exception as e:
        logger.error("Database health check failed", error=str(e))
        return {
            "status": "unhealthy",
            "error": str(e),
            "postgresql": {
                "status": "error",
                "pool": pg_status if "pg_status" in locals() else None,
            },
            "mysql": {
                "status": "error",
                "pool": mysql_status if "mysql_status" in locals() else None,
            },
        }
