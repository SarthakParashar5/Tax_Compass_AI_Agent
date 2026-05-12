"""
Tax Compass — Response Models (Pydantic)

Defines the shape of outgoing HTTP responses sent
back to NestJS / Next.js frontend.
"""

from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional


class SourceReference(BaseModel):
    """A single knowledge source that was referenced during retrieval."""

    source: str = Field(
        ...,
        description="Name of the knowledge source (e.g. 'ATO', filename)",
    )
    topic: str = Field(
        ...,
        description="Topic category (e.g. 'personal_tax', 'business_tax')",
    )
    relevance_score: float = Field(
        ...,
        description="Relevance match percentage (0-100)",
    )
    type: str = Field(
        ...,
        description="Source authority type ('authoritative' or 'general')",
    )
    snippet: str = Field(
        ...,
        description="Preview snippet of the retrieved passage (max 200 chars)",
    )


class ChatResponse(BaseModel):
    """Response returned after processing a chat message."""

    query: str = Field(
        ...,
        description="The original user query/message that was sent",
    )
    topic: Optional[str] = Field(
        default=None,
        description=(
            "Human-readable topic label for this response. "
            "In research mode this is the dynamically generated Research Type. "
            "In other modes it is derived from the detected intent."
        ),
    )
    confidence: Optional[float] = Field(
        default=None,
        description=(
            "Confidence score (0.00–1.00) for the response. "
            "Only present in 'research' session mode."
        ),
    )
    research_depth: Optional[str] = Field(
        default=None,
        description=(
            "Research depth indicator derived from confidence. "
            "'Deep Research Completed' when confidence >= 0.75, "
            "'Verification Recommended' when confidence < 0.75. "
            "Only present in 'research' session mode."
        ),
    )
    response: str = Field(
        ...,
        description=(
            "Agent's reply text (cleaned — confidence/research-type "
            "header lines are stripped and moved to dedicated fields)"
        ),
    )
    thread_id: str = Field(
        ...,
        description="Conversation thread ID",
    )
    session_mode: str = Field(
        default="compass_ai",
        description="Active session mode for this conversation",
    )
    intent: Optional[str] = Field(
        default=None,
        description="Detected user intent",
    )
    document_result: Optional[Dict[str, Any]] = Field(
        default=None,
        description="PDF generation result if a document was created",
    )
    sources: List[SourceReference] = Field(
        default_factory=list,
        description="Knowledge sources referenced by the AI to generate this response",
    )
    response_time_ms: int = Field(
        ...,
        description="Total AI processing time in milliseconds",
    )


class ConversationStartResponse(BaseModel):
    """Response when a new conversation session is created."""

    thread_id: str = Field(
        ...,
        description="Unique thread ID for this conversation",
    )
    session_mode: str = Field(
        ...,
        description="Session type: compass_ai, research, or order_document",
    )
    welcome_message: str = Field(
        ...,
        description="Initial greeting from Compass AI",
    )
    deep_research_enabled: bool = Field(
        default=False,
        description="Whether deep research with confidence scoring is active",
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
