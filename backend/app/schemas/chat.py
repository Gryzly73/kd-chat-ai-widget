"""
Chat-related Pydantic schemas
"""

from datetime import datetime
from ipaddress import IPv4Address, IPv6Address
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_serializer, field_validator


class ChatMessageBase(BaseModel):
    """Base chat message schema"""

    message_type: str = Field(
        ..., description="Type of message: 'user' or 'assistant'"
    )
    content: str = Field(..., description="Message content")
    message_metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class ChatMessageCreate(ChatMessageBase):
    """Schema for creating a chat message"""

    pass


class ChatMessageResponse(ChatMessageBase):
    """Schema for chat message response"""

    id: UUID
    session_id: UUID
    timestamp: datetime

    class Config:
        from_attributes = True


class ChatSessionBase(BaseModel):
    """Base chat session schema"""

    session_id: str = Field(..., description="Unique session identifier")
    user_ip: Optional[str] = Field(None, description="User IP address")
    user_agent: Optional[str] = Field(None, description="User agent string")


class ChatSessionCreate(ChatSessionBase):
    """Schema for creating a chat session"""

    pass


class ChatSessionResponse(ChatSessionBase):
    """Schema for chat session response"""

    id: UUID
    created_at: datetime
    updated_at: datetime
    messages: List[ChatMessageResponse] = Field(default_factory=list)

    @field_validator("user_ip", mode="before")
    @classmethod
    def validate_user_ip(cls, v) -> Optional[str]:
        """Convert IP address objects to strings during validation"""
        if v is None:
            return None
        if isinstance(v, (IPv4Address, IPv6Address)):
            return str(v)
        return v

    class Config:
        from_attributes = True


class WebSocketMessage(BaseModel):
    """Schema for WebSocket messages"""

    type: str = Field(
        ...,
        description="Message type: 'user_message', 'ai_response', 'error', 'connection'",
    )
    content: Optional[str] = Field(None, description="Message content")
    session_id: Optional[str] = Field(None, description="Session ID")
    error: Optional[str] = Field(
        None, description="Error message if type is 'error'"
    )
    message_metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class ChatHistoryRequest(BaseModel):
    """Schema for requesting chat history"""

    session_id: str = Field(..., description="Session ID to get history for")
    limit: Optional[int] = Field(
        50, description="Maximum number of messages to return"
    )
    offset: Optional[int] = Field(0, description="Number of messages to skip")


class ChatHistoryResponse(BaseModel):
    """Schema for chat history response"""

    session_id: str
    messages: List[ChatMessageResponse]
    total_count: int
    has_more: bool
