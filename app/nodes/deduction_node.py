"""
Tax Compass — Platform Support Node

PLATFORM SUPPORT MODE — No RAG retrieval needed.
The reasoning node handles platform questions using
the PLATFORM_SUPPORT_SYSTEM_PROMPT response library.
"""

from loguru import logger


def platform_support_node(state: dict) -> dict:
    """
    Platform Support mode.

    No vector store retrieval is needed — the reasoning node
    uses the built-in PLATFORM_SUPPORT_SYSTEM_PROMPT which
    contains the complete response library for:
    - Uploads, payments, subscriptions
    - Security, 2FA, profiles
    - AI Research, exports, agent consultation
    """
    logger.info("🛠️  Platform Support mode — no retrieval needed (using response library)")

    return {"retrieved_context": "", "sources": []}
