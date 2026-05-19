"""
Tax Compass — Local PDF Generator (Legacy Wrapper)

Wraps the production-grade ReportLab-based generators.
Maintained for backward compatibility — all actual PDF
generation is delegated to:
  - trust_deed_generator.py (Trust Deeds)
  - smsf_deed_generator.py  (SMSF Deeds)

Tax Summary PDFs use a simplified layout as they are
informational only (not legal deeds).
"""

from datetime import datetime
from loguru import logger

# ── Re-export production generators ──
from app.tools.trust_deed_generator import generate_trust_pdf    # noqa: F401
from app.tools.smsf_deed_generator import generate_smsf_pdf      # noqa: F401

# ── Tax Summary uses simplified layout (not a legal deed) ──
from app.tools.pdf_base import (
    PDF_DIR, generate_doc_id, get_legal_styles, build_doc,
    gold_rule, grey_rule, detail_table, disclaimer_block,
)


def generate_tax_summary_pdf(
    full_name: str,
    financial_year: str,
    employment_type: str,
    gross_income: float,
    total_deductions: float,
    tfn: str = "",
) -> dict:
    """Generate a professional Tax Summary Report PDF using ReportLab."""
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, Spacer

    doc_id = generate_doc_id("TAXSUM")
    timestamp = datetime.now()
    filename = f"{doc_id}_{full_name.replace(' ', '_')}.pdf"

    s = get_legal_styles()
    doc, filepath, first_page, later_pages = build_doc(
        filename, "Tax Summary Report", doc_id, timestamp
    )

    # ── Tax calculation (2024-25 rates) ──
    taxable_income = max(0, gross_income - total_deductions)
    if taxable_income <= 18200:
        tax_payable = 0
    elif taxable_income <= 45000:
        tax_payable = (taxable_income - 18200) * 0.16
    elif taxable_income <= 135000:
        tax_payable = 4288 + (taxable_income - 45000) * 0.30
    elif taxable_income <= 190000:
        tax_payable = 31288 + (taxable_income - 135000) * 0.37
    else:
        tax_payable = 51638 + (taxable_income - 190000) * 0.45
    medicare_levy = taxable_income * 0.02
    total_tax = tax_payable + medicare_levy

    elements = []
    el = elements.append

    el(Spacer(1, 18*mm))
    el(Paragraph("Tax Summary Report", s["title"]))
    el(Paragraph(f"Financial Year {financial_year}", s["subtitle"]))
    el(gold_rule())
    el(Spacer(1, 4*mm))

    # Personal Details
    el(Paragraph("1. Personal Details", s["heading1"]))
    rows = [
        ("Full Name:", full_name),
        ("Financial Year:", financial_year),
        ("Employment Type:", employment_type),
    ]
    if tfn:
        masked = "XXX XXX " + tfn[-3:] if len(tfn) >= 3 else tfn
        rows.append(("TFN:", masked))
    el(detail_table(rows, s))

    # Income Summary
    el(Paragraph("2. Income Summary", s["heading1"]))
    el(detail_table([
        ("Gross Income:", f"${gross_income:,.2f}"),
        ("Total Deductions:", f"${total_deductions:,.2f}"),
        ("Taxable Income:", f"${taxable_income:,.2f}"),
    ], s))

    # Tax Calculation
    el(Paragraph("3. Estimated Tax Calculation", s["heading1"]))
    el(detail_table([
        ("Income Tax Payable:", f"${tax_payable:,.2f}"),
        ("Medicare Levy (2%):", f"${medicare_levy:,.2f}"),
        ("Total Estimated Tax:", f"${total_tax:,.2f}"),
    ], s))

    effective_rate = (total_tax / gross_income * 100) if gross_income > 0 else 0
    el(Spacer(1, 3*mm))
    el(Paragraph(
        f"<b>Effective Tax Rate:</b> {effective_rate:.1f}%  |  "
        f"<b>Net Income After Tax:</b> ${gross_income - total_tax:,.2f}",
        s["body_bold"]
    ))

    # Tax Brackets
    el(Paragraph("4. Australian Tax Brackets (2024-25)", s["heading1"]))
    el(detail_table([
        ("$0 – $18,200:", "Nil"),
        ("$18,201 – $45,000:", "16c per $1 over $18,200"),
        ("$45,001 – $135,000:", "$4,288 + 30c per $1 over $45,000"),
        ("$135,001 – $190,000:", "$31,288 + 37c per $1 over $135,000"),
        ("$190,001+:", "$51,638 + 45c per $1 over $190,000"),
    ], s))

    elements.extend(disclaimer_block(s))

    doc.build(elements, onFirstPage=first_page, onLaterPages=later_pages)
    logger.success(f"📄 Tax Summary PDF generated: {filepath}")

    return {
        "documentId": doc_id,
        "filePath": str(filepath),
        "fileName": filename,
        "status": "GENERATED",
        "price": 29.95,
        "documentType": "Tax Summary Report",
        "fullName": full_name,
        "financialYear": financial_year,
        "taxableIncome": taxable_income,
        "estimatedTax": round(total_tax, 2),
    }
