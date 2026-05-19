"""
Tax Compass — PDF Generation Tools

LangChain tool functions that the agent can call to
generate PDF documents.

Currently uses LOCAL PDF generation (fpdf2) as a
self-contained fallback while the NestJS backend
PDF API is being developed.

When the backend is ready, swap the local generator
calls with the NestJS API calls.
"""

import json
from langchain_core.tools import tool
from loguru import logger


@tool
def generate_trust_document(
    trustName: str,
    trustType: str,
    trustee: str,
    beneficiaries: list[str],
    state: str,
    initialAssets: list[dict],
    distributionType: str,
) -> str:
    """Generate a Trust Document PDF. Call this ONLY after ALL required fields
    have been collected from the user: trustName, trustType, trustee, 
    beneficiaries (list), state, initialAssets (list of dicts with assetType and estimatedValue),
    and distributionType.

    The generated PDF will be saved locally and returned with a document ID.
    Returns the document ID, status, file path, and price.
    """
    from app.tools.local_pdf_generator import generate_trust_pdf

    logger.info(f"📄 Generating Trust Document: {trustName} ({trustType})")

    try:
        result = generate_trust_pdf(
            trust_name=trustName,
            trust_type=trustType,
            trustee=trustee,
            beneficiaries=beneficiaries,
            state=state,
            initial_assets=initialAssets,
            distribution_type=distributionType,
        )

        return (
            f"✅ Trust Document generated successfully!\n\n"
            f"📄 **Document ID**: {result['documentId']}\n"
            f"📋 **Document Type**: {result['documentType']}\n"
            f"🏷️ **Trust Name**: {result['trustName']}\n"
            f"📁 **File**: {result['fileName']}\n"
            f"📂 **Saved to**: {result['filePath']}\n"
            f"✨ **Status**: {result['status']}\n"
            f"💰 **Price**: ${result['price']:.2f} AUD\n\n"
            f"The document has been generated and saved locally. "
            f"Once the payment gateway is integrated, users will need "
            f"to complete payment to download the final version."
        )

    except Exception as e:
        logger.error(f"❌ Trust PDF generation failed: {e}")
        return (
            f"⚠️ Could not generate trust document. "
            f"Error: {str(e)}. Please try again."
        )


@tool
def generate_smsf_document(
    fundName: str,
    trusteeType: str,
    members: list[str],
    state: str,
    corporateCompanyName: str = None,
) -> str:
    """Generate a Self-Managed Super Fund (SMSF) Document PDF. Call this ONLY after 
    ALL required fields have been collected: fundName, trusteeType, members (list), state, 
    and optionally corporateCompanyName if trusteeType is 'Corporate Trustee'.

    The generated PDF will be saved locally and returned with a document ID.
    Returns document ID, status, file path and price.
    """
    from app.tools.local_pdf_generator import generate_smsf_pdf

    logger.info(f"📄 Generating SMSF Document: {fundName} ({trusteeType})")

    try:
        result = generate_smsf_pdf(
            fund_name=fundName,
            trustee_type=trusteeType,
            members=members,
            state=state,
            corporate_company_name=corporateCompanyName,
        )

        return (
            f"✅ SMSF Document generated successfully!\n\n"
            f"📄 **Document ID**: {result['documentId']}\n"
            f"📋 **Document Type**: {result['documentType']}\n"
            f"🏦 **Fund Name**: {result['fundName']}\n"
            f"📁 **File**: {result['fileName']}\n"
            f"📂 **Saved to**: {result['filePath']}\n"
            f"✨ **Status**: {result['status']}\n"
            f"💰 **Price**: ${result['price']:.2f} AUD\n\n"
            f"The document has been generated and saved locally. "
            f"Once the payment gateway is integrated, users will need "
            f"to complete payment to download the final version."
        )

    except Exception as e:
        logger.error(f"❌ SMSF PDF generation failed: {e}")
        return (
            f"⚠️ Could not generate SMSF document. "
            f"Error: {str(e)}. Please try again."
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

    The generated PDF will be saved locally.
    Returns document ID, status, estimated tax calculation, and file path.
    """
    from app.tools.local_pdf_generator import generate_tax_summary_pdf

    logger.info(f"📄 Generating Tax Summary for: {full_name} (FY {financial_year})")

    try:
        result = generate_tax_summary_pdf(
            full_name=full_name,
            financial_year=financial_year,
            employment_type=employment_type,
            gross_income=gross_income,
            total_deductions=total_deductions,
            tfn=tfn,
        )

        return (
            f"✅ Tax Summary Report generated successfully!\n\n"
            f"📄 **Document ID**: {result['documentId']}\n"
            f"📋 **Document Type**: {result['documentType']}\n"
            f"👤 **Prepared For**: {result['fullName']}\n"
            f"📅 **Financial Year**: {result['financialYear']}\n"
            f"💵 **Taxable Income**: ${result['taxableIncome']:,.2f}\n"
            f"🧾 **Estimated Tax**: ${result['estimatedTax']:,.2f}\n"
            f"📁 **File**: {result['fileName']}\n"
            f"📂 **Saved to**: {result['filePath']}\n"
            f"✨ **Status**: {result['status']}\n"
            f"💰 **Price**: ${result['price']:.2f} AUD\n\n"
            f"The document has been generated and saved locally."
        )

    except Exception as e:
        logger.error(f"❌ Tax Summary PDF generation failed: {e}")
        return (
            f"⚠️ Could not generate tax summary. "
            f"Error: {str(e)}. Please try again."
        )


@tool
def check_document_status(document_id: str) -> str:
    """Check the current status of a generated document.
    Returns the status and file path if available.
    """
    from pathlib import Path

    pdf_dir = Path(__file__).resolve().parent.parent.parent / "generated_pdfs"

    # Search for the document by ID prefix
    matching_files = list(pdf_dir.glob(f"{document_id}*"))

    if matching_files:
        filepath = matching_files[0]
        return (
            f"✅ Document **{document_id}** found.\n"
            f"📁 **File**: {filepath.name}\n"
            f"📂 **Location**: {filepath}\n"
            f"✨ **Status**: GENERATED\n\n"
            f"The document is available locally."
        )

    return (
        f"❌ Document **{document_id}** not found.\n"
        f"Please verify the document ID and try again."
    )


# ── Export all tools as a list for the agent ──
ALL_PDF_TOOLS = [
    generate_trust_document,
    generate_smsf_document,
    generate_tax_summary,
    check_document_status,
]
