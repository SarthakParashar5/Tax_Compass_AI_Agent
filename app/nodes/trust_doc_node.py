"""
Tax Compass — Trust Documents Order Node

TRUST DOCUMENTS ORDER MODE — Switches to structured
intake workflow.  Retrieves trust-specific knowledge then
the reasoning node handles the sequential field collection.
"""

from loguru import logger
from app.vectorstore.retriever import retrieve_relevant_context


def trust_documents_node(state: dict) -> dict:
    """
    Trust Documents Order mode.

    Retrieves trust-specific authoritative knowledge (trust types,
    trustee obligations, perpetuity periods, stamp duty).

    The reasoning node then uses TRUST_INTAKE_SYSTEM_PROMPT to
    guide the user through the sequential intake workflow:
    1. Trust type
    2. Trust name
    3. Trustee
    4. Appointor
    5. Beneficiaries
    6. State jurisdiction
    7. Vesting date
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

    logger.info("📜 Trust Documents Order mode — retrieving trust knowledge")

    enriched_query = (
        f"Australian trust deed trustee appointor beneficiary "
        f"discretionary family unit hybrid trust vesting perpetuity "
        f"stamp duty jurisdiction: {user_query}"
    )
    context, sources = retrieve_relevant_context(query=enriched_query, top_k=4)

    return {"retrieved_context": context, "sources": sources}
