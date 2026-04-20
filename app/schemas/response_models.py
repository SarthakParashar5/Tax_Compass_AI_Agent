"""
Compass AI — Response Models (Pydantic)

Defines the shape of outgoing HTTP responses sent
back to NestJS / Next.js frontend.
"""

from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional


class ChatResponse(BaseModel):
    """Response returned after processing a chat message."""

    response: str = Field(
        ...,
        description="Agent's reply text",
    )
    thread_id: str = Field(
        ...,
        description="Conversation thread ID",
    )
    intent: Optional[str] = Field(
        default=None,
        description="Detected user intent",
    )
    document_result: Optional[Dict[str, Any]] = Field(
        default=None,
        description="PDF generation result if a document was created",
    )


class ConversationStartResponse(BaseModel):
    """Response when a new conversation session is created."""

    thread_id: str = Field(
        ...,
        description="Unique thread ID for this conversation",
    )
    welcome_message: str = Field(
        ...,
        description="Initial greeting from Compass AI",
    )


class DocumentStatusResponse(BaseModel):
    """Response for document status / unlock queries."""

    document_id: str
    status: str = Field(
        ...,
        description="LOCKED or UNLOCKED",
    )
    download_url: Optional[str] = Field(
        default=None,
        description="Signed download URL (only if UNLOCKED)",
    )


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "healthy"
    service: str = "compass-ai-agent"
    version: str = "1.0.0"
