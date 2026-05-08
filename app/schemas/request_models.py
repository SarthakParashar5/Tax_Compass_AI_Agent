"""
Compass AI — Request Models (Pydantic)

Defines the shape of incoming HTTP requests from the
Next.js frontend (via NestJS gateway).

Includes strict validation for production use.
"""

import re
from pydantic import BaseModel, Field, field_validator
from typing import Dict, Any, Optional

MESSAGE_MIN_LENGTH = 1
MESSAGE_MAX_LENGTH = 4000
THREAD_ID_PATTERN = r"^thread_[a-zA-Z0-9]{8,32}$"


class ChatRequest(BaseModel):
    """Incoming chat message from the frontend."""

    message: str = Field(
        ...,
        min_length=MESSAGE_MIN_LENGTH,
        max_length=MESSAGE_MAX_LENGTH,
        description="User's chat message text",
        examples=["What deductions can I claim this year?"],
    )
    thread_id: str = Field(
        ...,
        pattern=THREAD_ID_PATTERN,
        description="Unique conversation thread ID for memory persistence",
        examples=["conv_abc123"],
    )
    user_info: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional user context from NestJS (userId, name, role, etc.)",
    )

    @field_validator("message")
    @classmethod
    def validate_message_content(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Message cannot be empty or whitespace only")
        return v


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
        min_length=1,
        max_length=100,
        description="UUID of the generated document",
    )
    payment_id: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Payment transaction ID from Stripe/payment gateway",
    )

    @field_validator("document_id", "payment_id")
    @classmethod
    def validate_ids(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("ID cannot be empty")
        return v.strip()
