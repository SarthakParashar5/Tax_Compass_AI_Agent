"""
Compass AI — PDF Generation Tools

LangChain tool functions that the agent can call to
generate PDF documents via the NestJS backend.

These replace Copilot Studio's REST API tool actions.
"""

import json
from langchain_core.tools import tool


@tool
def generate_trust_document(
    trust_name: str,
    trust_type: str,
    trustee_name: str,
    settlor_name: str,
    beneficiaries: list[str],
    trust_purpose: str,
) -> str:
    """Generate a Trust Document PDF. Call this ONLY after ALL required fields
    have been collected from the user: trust_name, trust_type, trustee_name,
    settlor_name, beneficiaries (list), and trust_purpose.

    The generated PDF will be LOCKED until the user completes payment.
    Returns the document ID, status, and price to unlock.
    """
    import asyncio
    from app.tools.nestjs_client import post_to_nestjs

    payload = {
        "trustName": trust_name,
        "trustType": trust_type,
        "trusteeName": trustee_name,
        "settlorName": settlor_name,
        "beneficiaries": beneficiaries,
        "trustPurpose": trust_purpose,
    }

    # Run async call from sync tool context
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            result = pool.submit(
                asyncio.run, post_to_nestjs("/documents/trust", payload)
            ).result()
    else:
        result = asyncio.run(post_to_nestjs("/documents/trust", payload))

    if result.get("error"):
        return (
            f"⚠️ Could not generate trust document. "
            f"Backend error: {result.get('detail', 'Unknown error')}. "
            f"Please try again later."
        )

    return (
        f"✅ Trust Document generated successfully!\n\n"
        f"📄 **Document ID**: {result.get('documentId', 'N/A')}\n"
        f"🔒 **Status**: {result.get('status', 'LOCKED')}\n"
        f"💰 **Price to unlock**: ${result.get('price', 0):.2f} AUD\n\n"
        f"Please complete payment to unlock and download your document."
    )


@tool
def generate_tax_summary(
    full_name: str,
    financial_year: str,
    employment_type: str,
    gross_income: float,
    total_deductions: float,
    tfn: str = "",
) -> str:
    """Generate a Tax Summary Report PDF. Call this ONLY after collecting:
    full_name, financial_year, employment_type, gross_income, total_deductions.
    TFN is optional.

    The generated PDF will be LOCKED until payment is completed.
    Returns document ID, status, and price.
    """
    import asyncio
    from app.tools.nestjs_client import post_to_nestjs

    payload = {
        "fullName": full_name,
        "financialYear": financial_year,
        "employmentType": employment_type,
        "grossIncome": gross_income,
        "totalDeductions": total_deductions,
        "tfn": tfn,
    }

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            result = pool.submit(
                asyncio.run, post_to_nestjs("/documents/tax-summary", payload)
            ).result()
    else:
        result = asyncio.run(post_to_nestjs("/documents/tax-summary", payload))

    if result.get("error"):
        return (
            f"⚠️ Could not generate tax summary. "
            f"Backend error: {result.get('detail', 'Unknown error')}. "
            f"Please try again later."
        )

    return (
        f"✅ Tax Summary Report generated successfully!\n\n"
        f"📄 **Document ID**: {result.get('documentId', 'N/A')}\n"
        f"🔒 **Status**: {result.get('status', 'LOCKED')}\n"
        f"💰 **Price to unlock**: ${result.get('price', 0):.2f} AUD\n\n"
        f"Please complete payment to unlock and download your document."
    )


@tool
def check_document_status(document_id: str) -> str:
    """Check the current status (LOCKED / UNLOCKED) of a generated document.
    Returns the status and download URL if unlocked.
    """
    import asyncio
    from app.tools.nestjs_client import get_from_nestjs

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            result = pool.submit(
                asyncio.run, get_from_nestjs(f"/documents/status/{document_id}")
            ).result()
    else:
        result = asyncio.run(get_from_nestjs(f"/documents/status/{document_id}"))

    if result.get("error"):
        return f"⚠️ Could not check document status: {result.get('detail', 'Unknown error')}"

    status = result.get("status", "UNKNOWN")
    if status == "UNLOCKED":
        url = result.get("downloadUrl", "")
        return (
            f"✅ Document **{document_id}** is **UNLOCKED**.\n"
            f"📥 Download URL: {url}"
        )

    return (
        f"🔒 Document **{document_id}** is still **LOCKED**.\n"
        f"Please complete payment to unlock."
    )


# ── Export all tools as a list for the agent ──
ALL_PDF_TOOLS = [
    generate_trust_document,
    generate_tax_summary,
    check_document_status,
]
