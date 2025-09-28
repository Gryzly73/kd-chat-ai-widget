"""
REST API endpoints for health functionality
"""

from fastapi import APIRouter

from app.core.config import settings
from app.core.logging import get_logger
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


# Health check endpoint
@router.get("/")
async def health_check():
    """Global health check endpoint"""
    return {
        "status": "healthy",
        "service": settings.global_.project_name,
        "version": settings.api.version,
    }
