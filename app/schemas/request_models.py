"""
Tax Compass — Request Models (Pydantic)

Defines the shape of incoming HTTP requests from the
Next.js frontend (via NestJS gateway).

Includes strict validation for production use.
"""

import re
from pydantic import BaseModel, Field, field_validator
from typing import Dict, Any, Optional

MESSAGE_MIN_LENGTH = 1
MESSAGE_MAX_LENGTH = 4000
THREAD_ID_PATTERN = r"^[a-zA-Z0-9_\-]{3,64}$"


VALID_SESSION_MODES = ("compass_ai", "research", "order_document")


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
    session_mode: Optional[str] = Field(
        default="compass_ai",
        description=(
            "Active session mode: 'compass_ai' (default chat), "
            "'research' (deep research with confidence scores), "
            "or 'order_document' (trust/SMSF intake workflow)"
        ),
        examples=["compass_ai"],
    )

    @field_validator("message")
    @classmethod
    def validate_message_content(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Message cannot be empty or whitespace only")
        return v

    @field_validator("session_mode")
    @classmethod
    def validate_session_mode(cls, v: str) -> str:
        if v and v not in VALID_SESSION_MODES:
            raise ValueError(
                f"session_mode must be one of {VALID_SESSION_MODES}, got '{v}'"
            )
        return v or "compass_ai"


class ConversationStartRequest(BaseModel):
    """Request to start a new conversation session."""

    user_info: Optional[Dict[str, Any]] = Field(
        default=None,
        description="User context from NestJS auth layer",
    )
    session_mode: Optional[str] = Field(
        default="compass_ai",
        description=(
            "Session type to start: 'compass_ai' (default chat), "
            "'research' (deep research with confidence scores), "
            "or 'order_document' (trust/SMSF intake workflow)"
        ),
        examples=["research"],
    )

    @field_validator("session_mode")
    @classmethod
    def validate_session_mode(cls, v: str) -> str:
        if v and v not in VALID_SESSION_MODES:
            raise ValueError(
                f"session_mode must be one of {VALID_SESSION_MODES}, got '{v}'"
            )
        return v or "compass_ai"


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
