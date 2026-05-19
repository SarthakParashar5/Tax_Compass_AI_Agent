"""
Tax Compass — CRAG Relevance Grader Node

Evaluates each retrieved document's relevance to the user
query BEFORE it reaches the reasoning node.  This is the
core of Corrective RAG (CRAG) — preventing hallucinations
by filtering out irrelevant context.

Grades:
  - "relevant"   → all docs useful, proceed to reasoning
  - "partial"    → some docs filtered, proceed with filtered set
  - "irrelevant" → no relevant docs found, trigger fallback

The grader uses Claude Sonnet (cheaper, faster) to avoid
adding significant cost to each query.
"""

import json
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage
from loguru import logger

from app.config import ANTHROPIC_API_KEY, CRAG_GRADER_MODEL


# ──────────────────────────────────────────────────────────────
# Grader System Prompt — tuned for Australian tax domain
# ──────────────────────────────────────────────────────────────
GRADER_SYSTEM_PROMPT = """\
You are a strict relevance grader for Australian tax law queries.

Given a user QUESTION and a RETRIEVED DOCUMENT, determine whether the document
contains information that **directly** helps answer the question.

## Grading Rules

1. Mark as **relevant** ONLY if the document directly addresses the user's
   question — e.g. the correct legislation section, the correct tax concept,
   or the correct ATO ruling/interpretation.

2. Mark as **irrelevant** if:
   - The document discusses a different tax topic entirely
   - The document is about the right topic but a different sub-rule or scenario
   - The document is too generic to meaningfully answer the specific question
   - The document discusses a different jurisdiction (e.g. US tax law)

3. In tax law, **partially relevant information can be misleading** — be strict.

## Response Format

Respond with ONLY a valid JSON object (no markdown fences, no extra text):
{"relevant": true, "reason": "brief 1-line explanation"}

or

{"relevant": false, "reason": "brief 1-line explanation"}
"""


def _get_grader_llm() -> ChatAnthropic:
    """Return a lightweight LLM for document grading."""
    return ChatAnthropic(
        model=CRAG_GRADER_MODEL,
        api_key=ANTHROPIC_API_KEY,
        temperature=0,
        max_tokens=150,
    )


def _extract_user_query(messages: list) -> str:
    """Extract the latest human message content."""
    for msg in reversed(messages):
        if hasattr(msg, "type") and msg.type == "human":
            return msg.content
        elif isinstance(msg, tuple) and msg[0] == "user":
            return msg[1]
    return ""


def _parse_grader_response(response_text: str) -> dict:
    """
    Parse the grader LLM's JSON response.
    Falls back to keyword matching if JSON parsing fails.
    """
    text = response_text.strip()

    # Remove markdown fences if present
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1]).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Fallback: keyword match
        lower = text.lower()
        if '"relevant": true' in lower or '"relevant":true' in lower:
            return {"relevant": True, "reason": "parsed via fallback"}
        return {"relevant": False, "reason": "could not parse grader response"}


def relevance_grader_node(state: dict) -> dict:
    """
    CRAG Relevance Grader — evaluates each retrieved passage.

    Flow:
    1. Split retrieved context into individual passages
    2. Grade each passage against the user query (LLM call)
    3. Filter out irrelevant passages
    4. Set retrieval_grade based on results:
       - "relevant"   → all/most docs are useful
       - "partial"    → some filtered out but enough remain
       - "irrelevant" → nothing useful found

    Returns updated state with:
    - retrieval_grade: str
    - retrieved_context: str (filtered)
    - graded_documents: list[dict] (grading details)
    """
    retrieved_context = state.get("retrieved_context", "")
    messages = state.get("messages", [])
    sources = state.get("sources", []) or []

    user_query = _extract_user_query(messages)

    # ── No context or no query → skip grading ──
    if not retrieved_context or retrieved_context == "No relevant knowledge found in knowledge base.":
        logger.info("📊 Grader: no context to grade → irrelevant")
        return {
            "retrieval_grade": "irrelevant",
            "graded_documents": [],
        }

    if not user_query:
        logger.warning("⚠️  Grader: no user query found → passing context through")
        return {"retrieval_grade": "relevant", "graded_documents": []}

    logger.info(f"📊 CRAG Grader: evaluating retrieved docs for: {user_query[:80]}…")

    # ── Split context into individual passages ──
    passages = [p.strip() for p in retrieved_context.split("\n\n---\n\n") if p.strip()]

    if not passages:
        return {"retrieval_grade": "irrelevant", "graded_documents": []}

    grader_llm = _get_grader_llm()

    relevant_passages = []
    relevant_sources = []
    graded_documents = []

    for i, passage in enumerate(passages):
        try:
            response = grader_llm.invoke([
                SystemMessage(content=GRADER_SYSTEM_PROMPT),
                HumanMessage(
                    content=f"QUESTION: {user_query}\n\nDOCUMENT:\n{passage}"
                ),
            ])

            result = _parse_grader_response(response.content)
            is_relevant = result.get("relevant", False)
            reason = result.get("reason", "no reason given")

            graded_documents.append({
                "index": i,
                "relevant": is_relevant,
                "reason": reason,
                "snippet": passage[:100] + "…",
            })

            if is_relevant:
                relevant_passages.append(passage)
                if i < len(sources):
                    relevant_sources.append(sources[i])

            logger.debug(
                f"   Doc {i + 1}/{len(passages)}: "
                f"{'✅ relevant' if is_relevant else '❌ irrelevant'} — {reason}"
            )

        except Exception as e:
            # On grading failure, keep the passage (safe fallback)
            logger.warning(f"   ⚠️  Grading failed for doc {i + 1}: {e} — keeping passage")
            relevant_passages.append(passage)
            if i < len(sources):
                relevant_sources.append(sources[i])
            graded_documents.append({
                "index": i,
                "relevant": True,
                "reason": f"grading error fallback: {e}",
                "snippet": passage[:100] + "…",
            })

    # ── Determine overall grade ──
    total = len(passages)
    relevant_count = len(relevant_passages)

    if relevant_count == 0:
        grade = "irrelevant"
        filtered_context = ""
        filtered_sources = []
    elif relevant_count >= total * 0.5:
        grade = "relevant"
        filtered_context = "\n\n---\n\n".join(relevant_passages)
        filtered_sources = relevant_sources
    else:
        grade = "partial"
        filtered_context = "\n\n---\n\n".join(relevant_passages)
        filtered_sources = relevant_sources

    logger.info(
        f"📊 CRAG Grading complete: {relevant_count}/{total} docs relevant "
        f"→ grade: {grade}"
    )

    return {
        "retrieval_grade": grade,
        "retrieved_context": filtered_context,
        "graded_documents": graded_documents,
        "sources": filtered_sources if filtered_sources else sources,
    }
