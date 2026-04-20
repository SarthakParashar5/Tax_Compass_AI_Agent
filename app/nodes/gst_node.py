"""
Compass AI — CGT Research Session Node

CAPITAL GAINS TAX RESEARCH SESSION MODE — Retrieves
CGT-specific legislation and ATO rulings for structured
research responses.
"""

from loguru import logger
from app.vectorstore.retriever import retrieve_relevant_context


def cgt_research_node(state: dict) -> dict:
    """
    CGT Research Session mode.

    Retrieves CGT-specific authoritative knowledge including:
    - s102-5 (CGT event definitions)
    - s104-10 (disposal events)
    - s110-25 (cost base)
    - s115-25 (discount eligibility)

    The reasoning node then uses CGT_RESEARCH_SYSTEM_PROMPT
    to structure the response with confidence header, legislative
    framework, example calculations, and timing rules.
    """
    messages = state.get("messages", [])

    user_query = ""
    for msg in reversed(messages):
        if hasattr(msg, "type") and msg.type == "human":
            user_query = msg.content
            break
        elif isinstance(msg, tuple) and msg[0] == "user":
            user_query = msg[1]
            break

    logger.info("📈 CGT Research Session mode — retrieving CGT knowledge")

    enriched_query = (
        f"Australian capital gains tax CGT event disposal cost base "
        f"discount 50% s102-5 s104-10 s110-25 s115-25 ITAA 1997 "
        f"main residence exemption rollover: {user_query}"
    )
    context = retrieve_relevant_context(query=enriched_query, top_k=5)

    return {"retrieved_context": context}
