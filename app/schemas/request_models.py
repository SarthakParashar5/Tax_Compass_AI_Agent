"""
Compass AI — Request Models (Pydantic)

Defines the shape of incoming HTTP requests from the
Next.js frontend (via NestJS gateway).
"""

from pydantic import BaseModel, Field
from typing import Dict, Any, Optional


class ChatRequest(BaseModel):
    """Incoming chat message from the frontend."""

    message: str = Field(
        ...,
        description="User's chat message text",
        examples=["What deductions can I claim this year?"],
    )
    thread_id: str = Field(
        ...,
        description="Unique conversation thread ID for memory persistence",
        examples=["conv_abc123"],
    )
    user_info: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional user context from NestJS (userId, name, role, etc.)",
    )


class ConversationStartRequest(BaseModel):
    """Request to start a new conversation session."""

    user_info: Optional[Dict[str, Any]] = Field(
        default=None,
        description="User context from NestJS auth layer",
    )


class DocumentUnlockRequest(BaseModel):
    """Request to unlock a document after payment verification."""

    document_id: str = Field(
        ...,
        description="UUID of the generated document",
    )
    payment_id: str = Field(
        ...,
        description="Payment transaction ID from Stripe/payment gateway",
    )
