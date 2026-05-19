"""
Tax Compass — Retrieval Node (General RAG)

General-purpose knowledge retrieval for queries that
don't match a specific topic.  Searches the full
authoritative knowledge base.

CRAG Enhancement:
When a ``refined_query`` exists in state (set by the
query refiner node), retrieval uses the refined query
instead of the raw user message for improved recall.
"""

from loguru import logger
from app.vectorstore.retriever import retrieve_relevant_context


def _extract_query(state: dict) -> str:
    """
    Extract the query to use for retrieval.
    Prefers refined_query (CRAG) over raw user message.
    """
    # ── Use refined query if available (CRAG retry path) ──
    refined = state.get("refined_query", "")
    if refined:
        logger.info("🔄 Using CRAG-refined query for retrieval")
        return refined

    # ── Fall back to raw user message ──
    messages = state.get("messages", [])
    for msg in reversed(messages):
        if hasattr(msg, "type") and msg.type == "human":
            return msg.content
        elif isinstance(msg, tuple) and msg[0] == "user":
            return msg[1]
    return ""


def general_retrieval_node(state: dict) -> dict:
    """
    Retrieve relevant authoritative content from the
    entire knowledge base for general tax queries.
    """
    user_query = _extract_query(state)

    if not user_query:
        logger.warning("⚠️  Retrieval node: no user message found")
        return {"retrieved_context": "", "sources": []}

    logger.info(f"🔍 General retrieval for: {user_query[:80]}…")

    context, sources = retrieve_relevant_context(query=user_query, top_k=4)
    logger.info(f"📚 Retrieved {len(context)} chars of context ({len(sources)} sources)")

    return {"retrieved_context": context, "sources": sources}


def personal_tax_node(state: dict) -> dict:
    """
    PERSONAL TAX MODE — Retrieve knowledge specific to
    deductions, residency, CGT, offsets, Medicare levy,
    salary packaging, superannuation.
    """
    user_query = _extract_query(state)

    logger.info("👤 Personal Tax mode — retrieving individual tax knowledge")

    enriched_query = (
        f"Australian individual personal tax deductions offsets "
        f"Medicare levy residency ITAA 1997: {user_query}"
    )
    context, sources = retrieve_relevant_context(query=enriched_query, top_k=4)

    return {"retrieved_context": context, "sources": sources}


def business_tax_node(state: dict) -> dict:
    """
    BUSINESS TAX MODE — Retrieve knowledge specific to
    GST, Division 7A, PSI rules, FBT, entity obligations,
    small business concessions.
    """
    user_query = _extract_query(state)

    logger.info("🏢 Business Tax mode — retrieving business/GST knowledge")

    enriched_query = (
        f"Australian business tax GST Division 7A PSI FBT "
        f"small business concessions entity obligations: {user_query}"
    )
    context, sources = retrieve_relevant_context(query=enriched_query, top_k=4)

    return {"retrieved_context": context, "sources": sources}


def tax_planning_node(state: dict) -> dict:
    """
    TAX PLANNING MODE — Retrieve knowledge specific to
    distribution timing, entity comparison, income vs capital,
    loss utilization, CGT concessions, Part IVA.
    """
    user_query = _extract_query(state)

    logger.info("📊 Tax Planning mode — retrieving planning/structuring knowledge")

    enriched_query = (
        f"Australian tax planning entity structure distribution "
        f"Part IVA anti-avoidance CGT concession loss carry forward: {user_query}"
    )
    context, sources = retrieve_relevant_context(query=enriched_query, top_k=4)

    return {"retrieved_context": context, "sources": sources}
