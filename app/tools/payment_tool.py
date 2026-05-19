"""
Tax Compass — Payment Verification Tool

LangChain tool that simulates payment verification locally.
When the NestJS backend payment API is ready, swap the
local logic with actual API calls.
"""

from langchain_core.tools import tool
from loguru import logger


@tool
def verify_payment_and_unlock(document_id: str, payment_reference: str) -> str:
    """Verify a payment and unlock a document. Call this when a user
    confirms they have completed payment for a generated document.

    Parameters
    ----------
    document_id : str
        The document ID returned during generation.
    payment_reference : str
        The payment transaction reference / receipt ID provided by the user.

    Returns the unlock result and download URL if successful.
    """
    from pathlib import Path

    logger.info(
        f"🔓 Payment verification request: doc={document_id}, ref={payment_reference}"
    )

    # Check if the document exists locally
    pdf_dir = Path(__file__).resolve().parent.parent.parent / "generated_pdfs"
    matching_files = list(pdf_dir.glob(f"{document_id}*"))

    if not matching_files:
        return (
            f"⚠️ Document **{document_id}** not found. "
            f"Please check your document ID and try again."
        )

    filepath = matching_files[0]

    # In local mode, accept any payment reference as valid
    # (since there's no real payment gateway yet)
    logger.success(
        f"✅ Payment verified (local mode): doc={document_id}, ref={payment_reference}"
    )

    return (
        f"✅ Payment verified! Document **{document_id}** is now **UNLOCKED**.\n\n"
        f"📄 **File**: {filepath.name}\n"
        f"📂 **Location**: {filepath}\n"
        f"📥 You can access your document at the path above.\n\n"
        f"*Note: In production, this would provide a secure download URL "
        f"via the payment gateway.*"
    )


ALL_PAYMENT_TOOLS = [verify_payment_and_unlock]
