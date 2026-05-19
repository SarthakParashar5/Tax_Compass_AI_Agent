"""
Tax Compass — Production Trust Deed PDF Generator

Generates a comprehensive, multi-page Australian Trust Deed
with proper legal clauses, schedules, definitions, and
execution blocks.  Uses ReportLab for professional typesetting.
"""

from datetime import datetime
from reportlab.lib.units import mm
from reportlab.platypus import Spacer, PageBreak, KeepTogether
from loguru import logger

from app.tools.pdf_base import (
    PDF_DIR, generate_doc_id, get_legal_styles, build_doc,
    gold_rule, grey_rule, detail_table, signature_block,
    disclaimer_block, NAVY, GOLD,
)


def generate_trust_pdf(
    trust_name: str,
    trust_type: str,
    trustee: str,
    beneficiaries: list,
    state: str,
    initial_assets: list = None,
    distribution_type: str = "Discretionary",
) -> dict:
    """Generate a production-grade Trust Deed PDF."""
    doc_id = generate_doc_id("TRUST")
    timestamp = datetime.now()
    vesting_date = timestamp.replace(year=timestamp.year + 80)
    filename = f"{doc_id}_{trust_name.replace(' ', '_')}.pdf"

    s = get_legal_styles()
    doc, filepath, first_page, later_pages = build_doc(
        filename, "Trust Deed", doc_id, timestamp
    )

    # Normalise beneficiaries
    bene_list = []
    for b in (beneficiaries or []):
        bene_list.append(b if isinstance(b, str) else str(b))

    elements = []
    el = elements.append  # shorthand

    # ════════════════════════════════════════════
    # COVER / TITLE
    # ════════════════════════════════════════════
    from reportlab.platypus import Paragraph
    el(Spacer(1, 8*mm))
    el(Paragraph(trust_name, s["title"]))
    el(Paragraph(f"{trust_type} Trust Deed", s["subtitle"]))
    el(gold_rule())
    el(Spacer(1, 2*mm))

    el(detail_table([
        ("Document ID:", doc_id),
        ("Trust Type:", trust_type),
        ("Jurisdiction:", f"{state}, Australia"),
        ("Date of Settlement:", timestamp.strftime("%d %B %Y")),
        ("Vesting Date:", f"{vesting_date.strftime('%d %B %Y')} (80-year perpetuity period)"),
        ("Distribution Method:", distribution_type),
        ("Status:", "DRAFT — FOR REVIEW"),
    ], s))

    el(Spacer(1, 3*mm))
    el(grey_rule())

    # ════════════════════════════════════════════
    # RECITALS
    # ════════════════════════════════════════════
    el(Paragraph("RECITALS", s["heading1"]))
    el(Paragraph(
        f"<b>A.</b> The Settlor wishes to create a trust to be known as the "
        f"<b>{trust_name}</b> (the \"Trust\") for the benefit of the Beneficiaries "
        f"named and described in this Deed and the Schedules hereto.", s["recital"]
    ))
    el(Paragraph(
        f"<b>B.</b> The Settlor has paid or transferred to the Trustee the sum of "
        f"Ten Dollars ($10.00) (the \"Settlement Sum\") to be held upon the trusts "
        f"and subject to the powers and provisions declared and contained in this Deed.",
        s["recital"]
    ))
    el(Paragraph(
        f"<b>C.</b> The Trustee, <b>{trustee}</b>, has agreed to act as Trustee "
        f"of the Trust upon the terms set out in this Deed.", s["recital"]
    ))
    el(Paragraph(
        f"<b>D.</b> This Trust Deed is governed by the laws of <b>{state}</b>, "
        f"Commonwealth of Australia.", s["recital"]
    ))

    # ════════════════════════════════════════════
    # PART 1 — DEFINITIONS
    # ════════════════════════════════════════════
    el(Paragraph("PART 1 — DEFINITIONS AND INTERPRETATION", s["heading1"]))
    el(Paragraph("1.1 Definitions", s["heading2"]))

    definitions = [
        ("<b>\"Appointor\"</b>", "means the person or persons named in Schedule 2, or their successors, who hold the power to appoint and remove the Trustee."),
        ("<b>\"Beneficiary\"</b>", "means any person or entity included in the class of Primary Beneficiaries or General Beneficiaries as defined in Schedule 3 and Schedule 4."),
        ("<b>\"Distribution Date\"</b>", "means 30 June in each year, or such other date as the Trustee may determine."),
        ("<b>\"Excluded Beneficiary\"</b>", "means any person or entity listed in Schedule 5."),
        ("<b>\"Income\"</b>", "means the net income of the Trust calculated in accordance with the Income Tax Assessment Act 1997 (Cth) and the Income Tax Assessment Act 1936 (Cth)."),
        ("<b>\"Trust Fund\"</b>", f"means the Settlement Sum together with all property, investments, and accumulated income held by the Trustee on trust under this Deed."),
        ("<b>\"Trustee\"</b>", f"means <b>{trustee}</b> or any successor trustee appointed under this Deed."),
        ("<b>\"Vesting Date\"</b>", f"means {vesting_date.strftime('%d %B %Y')}, being 80 years from the date of settlement, unless the Trust is terminated earlier in accordance with this Deed."),
    ]
    for term, defn in definitions:
        el(Paragraph(f"{term} — {defn}", s["clause"]))

    el(Paragraph("1.2 Interpretation", s["heading2"]))
    interp_rules = [
        "A reference to any legislation includes any statutory modification, re-enactment, or legislation made under it.",
        "Words importing the singular include the plural and vice versa.",
        "A reference to a person includes a corporation, partnership, joint venture, association, or government body.",
        "Headings are for convenience only and do not affect interpretation.",
    ]
    for i, rule in enumerate(interp_rules, 1):
        el(Paragraph(f"({chr(96+i)}) {rule}", s["sub_clause"]))

    # ════════════════════════════════════════════
    # PART 2 — ESTABLISHMENT
    # ════════════════════════════════════════════
    el(Paragraph("PART 2 — ESTABLISHMENT OF THE TRUST", s["heading1"]))
    el(Paragraph(
        f"2.1 The Settlor hereby declares that the Trustee shall hold the Settlement "
        f"Sum and all property that may from time to time be added to the Trust Fund "
        f"upon the trusts and subject to the powers and provisions set out in this Deed, "
        f"for the benefit of the Beneficiaries.", s["clause"]
    ))
    el(Paragraph(
        f"2.2 The Trust shall be known as the <b>{trust_name}</b>.", s["clause"]
    ))
    el(Paragraph(
        f"2.3 The Trust is established under the laws of <b>{state}</b>, "
        f"Commonwealth of Australia, and shall be administered in accordance "
        f"with those laws.", s["clause"]
    ))

    # ════════════════════════════════════════════
    # PART 3 — TRUSTEE POWERS
    # ════════════════════════════════════════════
    el(Paragraph("PART 3 — POWERS OF THE TRUSTEE", s["heading1"]))
    el(Paragraph(
        "3.1 In addition to any powers conferred by law, the Trustee shall have "
        "the following powers, exercisable at absolute discretion:", s["body"]
    ))
    powers = [
        "To invest, reinvest, and manage the Trust Fund in any form of investment the Trustee considers appropriate, including shares, property, managed funds, fixed interest, and any other asset class.",
        "To borrow money, with or without security, and to charge or mortgage any Trust property as security for such borrowing.",
        "To lend money from the Trust Fund to any Beneficiary upon such terms as the Trustee determines, subject to Division 7A of the Income Tax Assessment Act 1936 (Cth) where applicable.",
        "To carry on or participate in any business or venture, whether alone or in partnership or joint venture with others.",
        "To employ or engage professional advisors including accountants, solicitors, financial planners, and investment managers, and to pay their fees from the Trust Fund.",
        "To distribute income and capital of the Trust Fund to any Beneficiary or Beneficiaries in such proportions and at such times as the Trustee determines.",
        "To accumulate income in any income year by resolution or by default, and to add accumulated income to the capital of the Trust Fund.",
        "To apply income or capital for the maintenance, education, advancement, or benefit of any Beneficiary.",
        "To open and operate bank accounts in the name of the Trust.",
        "To commence, defend, or settle any legal proceedings on behalf of the Trust.",
    ]
    for i, power in enumerate(powers, 1):
        el(Paragraph(f"({chr(96+i)}) {power}", s["sub_clause"]))

    # ════════════════════════════════════════════
    # PART 4 — INCOME DISTRIBUTION
    # ════════════════════════════════════════════
    el(Paragraph("PART 4 — INCOME AND CAPITAL DISTRIBUTION", s["heading1"]))
    el(Paragraph(
        f"4.1 <b>Income Distribution.</b> On or before each Distribution Date, the Trustee "
        f"may, at absolute discretion, distribute the whole or any part of the net income "
        f"of the Trust for that income year to such Beneficiary or Beneficiaries and in "
        f"such proportions as the Trustee determines. Distribution method: <b>{distribution_type}</b>.",
        s["clause"]
    ))
    el(Paragraph(
        "4.2 <b>Accumulation.</b> To the extent that the Trustee does not distribute "
        "income in any income year, such undistributed income shall be accumulated and "
        "added to the capital of the Trust Fund. The Trustee shall ensure compliance with "
        "section 99A of the Income Tax Assessment Act 1936 (Cth) regarding undistributed income.",
        s["clause"]
    ))
    el(Paragraph(
        "4.3 <b>Streaming.</b> The Trustee may, to the extent permitted by law, stream "
        "particular classes of income (including capital gains, franked distributions, and "
        "foreign source income) to specific Beneficiaries in accordance with Division 6 of "
        "Part III of the Income Tax Assessment Act 1936 (Cth).", s["clause"]
    ))
    el(Paragraph(
        "4.4 <b>Capital Distribution.</b> The Trustee may at any time distribute the whole "
        "or any part of the capital of the Trust Fund to any Beneficiary or Beneficiaries.",
        s["clause"]
    ))

    # ════════════════════════════════════════════
    # PART 5 — APPOINTOR
    # ════════════════════════════════════════════
    el(Paragraph("PART 5 — APPOINTOR", s["heading1"]))
    el(Paragraph(
        "5.1 The Appointor named in Schedule 2 shall have the power to remove the "
        "existing Trustee and appoint a new Trustee by notice in writing.",
        s["clause"]
    ))
    el(Paragraph(
        "5.2 The office of Appointor may be transferred by the Appointor to another "
        "person by instrument in writing, or shall pass upon the death, incapacity, or "
        "bankruptcy of the Appointor to such person as specified in Schedule 2.",
        s["clause"]
    ))

    # ════════════════════════════════════════════
    # PART 6 — VESTING
    # ════════════════════════════════════════════
    el(Paragraph("PART 6 — VESTING AND TERMINATION", s["heading1"]))
    el(Paragraph(
        f"6.1 The Trust shall vest on the <b>Vesting Date</b> being "
        f"<b>{vesting_date.strftime('%d %B %Y')}</b>, or such earlier date as the "
        f"Trustee determines. This is in compliance with the rule against perpetuities "
        f"applicable in {state}.", s["clause"]
    ))
    el(Paragraph(
        "6.2 Upon vesting, the Trustee shall distribute all remaining Trust Fund assets "
        "to the Beneficiaries in such proportions as the Trustee determines, or failing "
        "such determination, equally among the Primary Beneficiaries.", s["clause"]
    ))

    # ════════════════════════════════════════════
    # PART 7 — VARIATION
    # ════════════════════════════════════════════
    el(Paragraph("PART 7 — AMENDMENT AND VARIATION", s["heading1"]))
    el(Paragraph(
        "7.1 The Trustee may, with the written consent of the Appointor, amend or "
        "vary this Deed by supplemental deed, provided that no amendment shall:",
        s["clause"]
    ))
    el(Paragraph("(a) cause the Trust to fail or become void;", s["sub_clause"]))
    el(Paragraph("(b) extend the Vesting Date beyond the perpetuity period;", s["sub_clause"]))
    el(Paragraph("(c) benefit the Settlor;", s["sub_clause"]))
    el(Paragraph("(d) breach any provision of the Income Tax Assessment Act 1936 (Cth) or Income Tax Assessment Act 1997 (Cth).", s["sub_clause"]))

    # ════════════════════════════════════════════
    # PART 8 — TRUSTEE LIABILITY
    # ════════════════════════════════════════════
    el(Paragraph("PART 8 — TRUSTEE INDEMNITY AND LIABILITY", s["heading1"]))
    el(Paragraph(
        "8.1 The Trustee shall be entitled to be indemnified out of the Trust Fund "
        "for all liabilities, costs, and expenses properly incurred in the administration "
        "of the Trust.", s["clause"]
    ))
    el(Paragraph(
        "8.2 The Trustee shall not be personally liable for any loss to the Trust Fund "
        "except to the extent that such loss is caused by the Trustee's own fraud, "
        "wilful default, or gross negligence.", s["clause"]
    ))

    # ════════════════════════════════════════════
    # PART 9 — GOVERNING LAW
    # ════════════════════════════════════════════
    el(Paragraph("PART 9 — GOVERNING LAW AND STAMP DUTY", s["heading1"]))
    el(Paragraph(
        f"9.1 This Deed is governed by and shall be construed in accordance with "
        f"the laws of <b>{state}</b>, Commonwealth of Australia.", s["clause"]
    ))
    el(Paragraph(
        f"9.2 The Trustee shall ensure that this Deed is duly stamped in accordance "
        f"with the stamp duty legislation of {state}, if applicable.", s["clause"]
    ))

    # ════════════════════════════════════════════
    # SCHEDULES
    # ════════════════════════════════════════════
    el(PageBreak())
    el(Paragraph("SCHEDULES", s["title"]))
    el(gold_rule())

    # Schedule 1 — Trust Details
    el(Paragraph("SCHEDULE 1 — TRUST DETAILS", s["heading1"]))
    sched_rows = [
        ("Trust Name:", trust_name),
        ("Trust Type:", trust_type),
        ("Date of Settlement:", timestamp.strftime("%d %B %Y")),
        ("Settlement Sum:", "$10.00 (Ten Dollars)"),
        ("Vesting Date:", vesting_date.strftime("%d %B %Y")),
        ("Jurisdiction:", f"{state}, Australia"),
        ("Distribution Method:", distribution_type),
    ]
    el(detail_table(sched_rows, s))

    # Schedule 2 — Trustee and Appointor
    el(Paragraph("SCHEDULE 2 — TRUSTEE AND APPOINTOR", s["heading1"]))
    el(detail_table([
        ("Trustee:", trustee),
        ("Appointor:", "[To be specified upon execution]"),
        ("Successor Appointor:", "[To be specified upon execution]"),
    ], s))

    # Schedule 3 — Primary Beneficiaries
    el(Paragraph("SCHEDULE 3 — PRIMARY BENEFICIARIES", s["heading1"]))
    for i, bene in enumerate(bene_list, 1):
        el(Paragraph(f"{i}. {bene}", s["schedule_item"]))
    if not bene_list:
        el(Paragraph("[To be specified upon execution]", s["schedule_item"]))

    # Schedule 4 — General Beneficiaries
    el(Paragraph("SCHEDULE 4 — GENERAL BENEFICIARIES", s["heading1"]))
    el(Paragraph(
        "The class of General Beneficiaries includes: any spouse, child, grandchild, "
        "parent, sibling, or remoter issue of any Primary Beneficiary; any company, "
        "trust, or entity controlled by a Primary Beneficiary; and any charity or "
        "not-for-profit organisation nominated by the Trustee.", s["schedule_item"]
    ))

    # Schedule 5 — Excluded Beneficiaries
    el(Paragraph("SCHEDULE 5 — EXCLUDED BENEFICIARIES", s["heading1"]))
    el(Paragraph("[Nil unless specified upon execution]", s["schedule_item"]))

    # Schedule 6 — Initial Assets
    if initial_assets:
        el(Paragraph("SCHEDULE 6 — INITIAL TRUST ASSETS", s["heading1"]))
        asset_rows = []
        for i, asset in enumerate(initial_assets, 1):
            if isinstance(asset, dict):
                desc = asset.get("assetType", asset.get("description", f"Asset {i}"))
                val = asset.get("estimatedValue", "N/A")
                asset_rows.append((f"Asset {i}:", f"{desc} — Estimated Value: ${val}"))
            else:
                asset_rows.append((f"Asset {i}:", str(asset)))
        el(detail_table(asset_rows, s))

    # ════════════════════════════════════════════
    # EXECUTION
    # ════════════════════════════════════════════
    el(PageBreak())
    el(Paragraph("EXECUTION", s["title"]))
    el(gold_rule())
    el(Paragraph(
        f"EXECUTED AS A DEED on the ______ day of __________________ 20______",
        s["body_bold"]
    ))
    el(Spacer(1, 4*mm))
    el(Paragraph("Settlor", s["heading2"]))
    elements.extend(signature_block("[Settlor Name]", "Settlor", s))

    el(Paragraph("Trustee", s["heading2"]))
    elements.extend(signature_block(trustee, "Trustee", s))

    el(Paragraph("Appointor", s["heading2"]))
    elements.extend(signature_block("[Appointor Name]", "Appointor", s))

    # Disclaimer
    elements.extend(disclaimer_block(s))

    # ════════════════════════════════════════════
    # BUILD
    # ════════════════════════════════════════════
    doc.build(elements, onFirstPage=first_page, onLaterPages=later_pages)
    logger.success(f"📄 Trust Deed PDF generated: {filepath}")

    return {
        "documentId": doc_id,
        "filePath": str(filepath),
        "fileName": filename,
        "status": "GENERATED",
        "price": 49.95,
        "documentType": "Trust Deed",
        "trustName": trust_name,
        "trustType": trust_type,
    }
