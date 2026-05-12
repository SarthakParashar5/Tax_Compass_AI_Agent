"""
Tax Compass — SMSF Document Node

Dedicated node for SMSF document queries.
Retrieves SMSF-specific context before reasoning.
"""

from loguru import logger
from app.vectorstore.retriever import retrieve_relevant_context


def smsf_documents_node(state: dict) -> dict:
    """
    Enrich state with SMSF-specific legislation context.
    The reasoning node will then decide whether to:
    - Answer a question about SMSFs, OR
    - Call the generate_smsf_document tool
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

    logger.info(f"📜 SMSF doc node — retrieving SMSF-specific context")

    enriched_query = f"SMSF self managed super fund trustee member Australia: {user_query}"
    context, sources = retrieve_relevant_context(query=enriched_query, top_k=3)

    return {"retrieved_context": context, "sources": sources}
