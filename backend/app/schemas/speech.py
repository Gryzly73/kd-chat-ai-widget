"""Speech API schemas."""

from typing import Optional

from pydantic import BaseModel, Field


class TTSRequest(BaseModel):
    """Text-to-speech request schema."""

    text: str = Field(
        ..., description="Text to synthesize", min_length=1, max_length=5000
    )
    voice: Optional[str] = Field(default="alena", description="Voice name")
    lang: Optional[str] = Field(default="ru-RU", description="Language code")
    format: Optional[str] = Field(
        default="oggopus", description="Audio format"
    )


class TTSResponse(BaseModel):
    """Text-to-speech response schema."""

    status: str = Field(..., description="Response status")
    message: str = Field(..., description="Response message")
