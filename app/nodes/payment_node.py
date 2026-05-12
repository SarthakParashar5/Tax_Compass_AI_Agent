"""
Tax Compass — Payment Node

Handles payment-related queries (document unlock,
payment verification, payment status).
No RAG retrieval needed — reasoning node handles
it via tool calls.
"""

from loguru import logger


def payment_node(state: dict) -> dict:
    """
    Payment flow handler.

    No RAG context needed — the reasoning node with
    bound tools (verify_payment_and_unlock, check_document_status)
    handles payment queries.
    """
    logger.info("💳 Payment node — routing to reasoning with payment tools")
    return {"retrieved_context": ""}
