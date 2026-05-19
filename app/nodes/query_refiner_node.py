"""
Tax Compass — CRAG Query Refinement Node

When the relevance grader finds retrieved docs are
irrelevant, this node rewrites the user's query to
improve retrieval results on a second attempt.

This avoids the cost of web search when the knowledge
base likely HAS the answer but the original query
didn't match well.

Only runs ONCE per query (prevents infinite loops).
"""

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage
from loguru import logger

from app.config import ANTHROPIC_API_KEY, CRAG_GRADER_MODEL


REFINER_SYSTEM_PROMPT = """\
You are a query rewriting specialist for Australian tax law search.

Given a user's original question that failed to retrieve relevant documents
from a tax knowledge base, rewrite it to improve vector search recall.

## Rewriting Strategy

1. Add relevant legislative context keywords (e.g. "ITAA 1997", "CGT", "Division 7A")
2. Expand abbreviations (e.g. "WFH" → "work from home deductions")
3. Include synonyms and related legal terms
4. Keep the core intent of the original question
5. Make the query more specific to Australian tax law

## Response Format

Respond with ONLY the rewritten query text — nothing else.
No explanations, no markdown, no labels. Just the improved query string.
"""


def _extract_user_query(messages: list) -> str:
    """Extract the latest human message content."""
    for msg in reversed(messages):
        if hasattr(msg, "type") and msg.type == "human":
            return msg.content
        elif isinstance(msg, tuple) and msg[0] == "user":
            return msg[1]
    return ""


def query_refiner_node(state: dict) -> dict:
    """
    CRAG Query Refinement — rewrites the user query for
    better retrieval results on a second attempt.

    Guards:
    - Only runs if query_refined is False (max 1 retry)
    - Uses the cheaper Sonnet model for rewriting

    Returns updated state with:
    - refined_query: str (the rewritten query)
    - query_refined: bool (True — prevents re-entry)
    """
    messages = state.get("messages", [])
    user_query = _extract_user_query(messages)

    if not user_query:
        logger.warning("⚠️  Query refiner: no user query found")
        return {"query_refined": True}

    logger.info(f"🔄 CRAG Query Refinement for: {user_query[:80]}…")

    try:
        refiner_llm = ChatAnthropic(
            model=CRAG_GRADER_MODEL,
            api_key=ANTHROPIC_API_KEY,
            temperature=0.2,
            max_tokens=300,
        )

        response = refiner_llm.invoke([
            SystemMessage(content=REFINER_SYSTEM_PROMPT),
            HumanMessage(content=f"Original query: {user_query}"),
        ])

        refined_query = response.content.strip()

        logger.info(f"🔄 Refined query: {refined_query[:100]}…")

        return {
            "refined_query": refined_query,
            "query_refined": True,
        }

    except Exception as e:
        logger.error(f"❌ Query refinement failed: {e}")
        return {
            "refined_query": user_query,
            "query_refined": True,
        }
