"""
Tax Compass — Agent State Schema

Defines the TypedDict that flows through every node
in the LangGraph. Equivalent to Copilot Studio's
conversation variables + session context.

The state carries:
- messages      → full conversation history
- intent        → detected topic (1 of 7 Copilot Studio topics)
- user_info     → context from NestJS auth layer
- document_result → PDF generation result
- retrieved_context → RAG-retrieved authoritative knowledge
"""

from __future__ import annotations

from typing import Annotated, Any, Dict, List, Literal, Optional
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


# Supported intents (matching 7 Copilot Studio topics + fallback)
IntentType = Literal[
    "personal_tax",
    "business_tax",
    "tax_planning",
    "trust_documents_order",
    "smsf_documents_order",
    "platform_support",
    "general_chat",
]

# Session modes — controls confidence header visibility
SessionMode = Literal[
    "compass_ai",
    "research",
    "order_document",
]


class AgentState(TypedDict):
    """
    Shared state that every LangGraph node reads and writes.

    Fields
    ------
    messages : list[BaseMessage]
        Full conversation history (auto-appended via ``add_messages``).
    intent : str
        Detected user topic. One of:
        personal_tax, business_tax, tax_planning,
        trust_documents_order, smsf_documents_order, platform_support,
        general_chat.
    session_mode : str
        The active UI session mode. One of:
        compass_ai, research, order_document.
        Confidence headers are ONLY displayed in ``research`` mode.
    user_info : dict
        Contextual user data passed by NestJS (userId, name, role, etc.).
    document_result : dict | None
        PDF generation result (documentId, status, price, downloadUrl).
    retrieved_context : str
        RAG-retrieved authoritative knowledge text from Qdrant.
    sources : list[dict]
        Structured source metadata from retrieval (source name, topic,
        relevance_score, type, snippet). Passed to the API response so
        the backend developer can show which knowledge sources were used.
    """

    messages: Annotated[List[BaseMessage], add_messages]
    intent: str
    session_mode: str
    user_info: Dict[str, Any]
    document_result: Optional[Dict[str, Any]]
    retrieved_context: str
    sources: Optional[List[Dict[str, Any]]]

    # ── CRAG (Corrective RAG) fields ──
    retrieval_grade: Optional[str]
    """
    Relevance grade from the CRAG grader node.
    Values: "relevant" | "partial" | "irrelevant"
    """
    graded_documents: Optional[List[Dict[str, Any]]]
    """Per-document grading results from the relevance grader."""
    refined_query: Optional[str]
    """Rewritten query from the query refiner node."""
    query_refined: Optional[bool]
    """Whether the query has already been refined (max 1 retry)."""
    web_search_used: Optional[bool]
    """Whether web search fallback was triggered."""
