"""
Image analysis schemas for request/response handling.
"""

from typing import Optional

from pydantic import BaseModel, Field


class ImageAnalysisRequest(BaseModel):
    """Request schema for image analysis."""

    prompt: str = Field(
        default="Объясните, что изображено на фотографии, перечислите все предметы и опишите все детали.",
        description="Prompt for image analysis",
    )
    session_id: Optional[str] = Field(
        default=None, description="Chat session ID for context"
    )


class ImageAnalysisResponse(BaseModel):
    """Response schema for image analysis."""

    description: str = Field(description="AI-generated image description")
    status: str = Field(default="success", description="Processing status")
    image_url: Optional[str] = Field(
        default=None,
        description="Temporary URL for uploaded image (if needed)",
    )
