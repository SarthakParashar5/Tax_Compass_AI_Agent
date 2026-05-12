"""
Tax Compass — Payment Verification Tool

LangChain tool that checks payment status with the
NestJS backend.  Used after a user says they have paid.
"""

from langchain_core.tools import tool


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
    import asyncio
    from app.tools.nestjs_client import post_to_nestjs

    payload = {
        "documentId": document_id,
        "paymentReference": payment_reference,
    }

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            result = pool.submit(
                asyncio.run,
                post_to_nestjs("/payments/verify-and-unlock", payload),
            ).result()
    else:
        result = asyncio.run(
            post_to_nestjs("/payments/verify-and-unlock", payload)
        )

    if result.get("error"):
        return (
            f"⚠️ Payment verification failed: {result.get('detail', 'Unknown error')}. "
            f"Please check your payment reference and try again."
        )

    status = result.get("status", "UNKNOWN")
    if status == "UNLOCKED":
        url = result.get("downloadUrl", "")
        return (
            f"✅ Payment verified! Document **{document_id}** is now **UNLOCKED**.\n"
            f"📥 Download your document here: {url}"
        )

    return (
        f"⏳ Payment is being processed for document **{document_id}**.\n"
        f"Current status: **{status}**. Please wait a moment and try again."
    )


ALL_PAYMENT_TOOLS = [verify_payment_and_unlock]
