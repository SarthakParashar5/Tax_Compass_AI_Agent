"""
Tax Compass — Production SMSF Trust Deed PDF Generator

Generates a comprehensive Self-Managed Superannuation Fund
Trust Deed with SIS Act 1993 compliance clauses, investment
strategy provisions, member benefit rules, and execution blocks.
"""

from datetime import datetime
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Spacer, PageBreak
from loguru import logger

from app.tools.pdf_base import (
    PDF_DIR, generate_doc_id, get_legal_styles, build_doc,
    gold_rule, grey_rule, detail_table, signature_block,
    disclaimer_block,
)


def generate_smsf_pdf(
    fund_name: str,
    trustee_type: str,
    members: list,
    state: str,
    corporate_company_name: str = None,
) -> dict:
    """Generate a production-grade SMSF Trust Deed PDF."""
    doc_id = generate_doc_id("SMSF")
    timestamp = datetime.now()
    filename = f"{doc_id}_{fund_name.replace(' ', '_')}.pdf"

    s = get_legal_styles()
    doc, filepath, first_page, later_pages = build_doc(
        filename, "SMSF Trust Deed", doc_id, timestamp
    )

    member_list = []
    for m in (members or []):
        member_list.append(m if isinstance(m, str) else str(m))

    trustee_name = corporate_company_name if (
        trustee_type.lower().startswith("corporate") and corporate_company_name
    ) else ", ".join(member_list) if member_list else "[To be specified]"

    elements = []
    el = elements.append

    # ════════════════════════════════════════════
    # COVER
    # ════════════════════════════════════════════
    el(Spacer(1, 8*mm))
    el(Paragraph(fund_name, s["title"]))
    el(Paragraph("Self-Managed Superannuation Fund — Trust Deed", s["subtitle"]))
    el(gold_rule())
    el(Spacer(1, 2*mm))

    cover_rows = [
        ("Document ID:", doc_id),
        ("Fund Name:", fund_name),
        ("Trustee Type:", trustee_type),
        ("Jurisdiction:", f"{state}, Australia"),
        ("Date of Establishment:", timestamp.strftime("%d %B %Y")),
        ("Status:", "DRAFT — FOR REVIEW"),
    ]
    if corporate_company_name and trustee_type.lower().startswith("corporate"):
        cover_rows.insert(3, ("Corporate Trustee:", corporate_company_name))
    el(detail_table(cover_rows, s))
    el(Spacer(1, 3*mm))
    el(grey_rule())

    # ════════════════════════════════════════════
    # RECITALS
    # ════════════════════════════════════════════
    el(Paragraph("RECITALS", s["heading1"]))
    el(Paragraph(
        f"<b>A.</b> The Trustee wishes to establish a self-managed superannuation fund "
        f"to be known as the <b>{fund_name}</b> (the \"Fund\") in accordance with the "
        f"Superannuation Industry (Supervision) Act 1993 (Cth) (\"SIS Act\").",
        s["recital"]
    ))
    el(Paragraph(
        f"<b>B.</b> The Fund is established for the sole purpose of providing "
        f"retirement benefits to its Members or, in the event of a Member's death, "
        f"death benefits to their dependants, in compliance with the sole purpose "
        f"test under section 62 of the SIS Act.", s["recital"]
    ))
    el(Paragraph(
        f"<b>C.</b> The Trustee undertakes to administer the Fund in compliance "
        f"with all applicable superannuation legislation, including the SIS Act, "
        f"the Superannuation Guarantee (Administration) Act 1992 (Cth), and the "
        f"Income Tax Assessment Act 1997 (Cth).", s["recital"]
    ))

    # ════════════════════════════════════════════
    # PART 1 — DEFINITIONS
    # ════════════════════════════════════════════
    el(Paragraph("PART 1 — DEFINITIONS AND INTERPRETATION", s["heading1"]))
    definitions = [
        ("<b>\"ATO\"</b>", "means the Australian Taxation Office."),
        ("<b>\"Binding Death Benefit Nomination\"</b> (BDBN)",
         "means a valid written direction by a Member specifying the person(s) to "
         "receive the Member's benefits upon death, binding on the Trustee under "
         "regulation 6.17A of the SIS Regulations."),
        ("<b>\"Condition of Release\"</b>",
         "means a condition specified in Schedule 1 to the SIS Regulations that "
         "must be met before a Member's benefits can be paid."),
        ("<b>\"Fund\"</b>", f"means the <b>{fund_name}</b>."),
        ("<b>\"Member\"</b>", "means a person admitted to membership of the Fund "
         "in accordance with this Deed."),
        ("<b>\"SIS Act\"</b>", "means the Superannuation Industry (Supervision) "
         "Act 1993 (Cth), as amended from time to time."),
        ("<b>\"SIS Regulations\"</b>", "means the Superannuation Industry "
         "(Supervision) Regulations 1994 (Cth)."),
        ("<b>\"Trustee\"</b>", f"means {trustee_name}, or any replacement trustee "
         "appointed under this Deed."),
    ]
    for term, defn in definitions:
        el(Paragraph(f"{term} — {defn}", s["clause"]))

    # ════════════════════════════════════════════
    # PART 2 — ESTABLISHMENT & COMPLIANCE
    # ════════════════════════════════════════════
    el(Paragraph("PART 2 — ESTABLISHMENT AND COMPLIANCE", s["heading1"]))
    el(Paragraph(
        f"2.1 The Fund is established as a self-managed superannuation fund as "
        f"defined in section 17A of the SIS Act.", s["clause"]
    ))
    el(Paragraph(
        "2.2 The Trustee must ensure the Fund is at all times a complying "
        "superannuation fund within the meaning of Part 5 of the SIS Act and "
        "is eligible for concessional tax treatment under the Income Tax "
        "Assessment Act 1997 (Cth).", s["clause"]
    ))
    el(Paragraph(
        "2.3 In the event of any inconsistency between this Deed and the SIS Act "
        "or any other applicable legislation, the legislation shall prevail to the "
        "extent of the inconsistency.", s["clause"]
    ))
    el(Paragraph(
        "2.4 The Fund shall be registered with the ATO and shall maintain an "
        "Australian Business Number (ABN) and Tax File Number (TFN).", s["clause"]
    ))

    # ════════════════════════════════════════════
    # PART 3 — TRUSTEE PROVISIONS
    # ════════════════════════════════════════════
    el(PageBreak())
    el(Paragraph("PART 3 — TRUSTEE PROVISIONS", s["heading1"]))

    if trustee_type.lower().startswith("corporate"):
        el(Paragraph(
            f"3.1 The Trustee of the Fund is <b>{corporate_company_name or '[Company Name]'}</b>, "
            f"a company acting as corporate trustee. Each Member of the Fund must be a "
            f"director of the corporate trustee, in compliance with section 17A of the SIS Act.",
            s["clause"]
        ))
    else:
        el(Paragraph(
            "3.1 The Trustees of the Fund are the individual Members listed in "
            "Schedule 1. Each Member must also be a trustee, and each trustee must "
            "also be a member, in compliance with section 17A of the SIS Act.",
            s["clause"]
        ))

    el(Paragraph("3.2 <b>Trustee Obligations.</b> The Trustee must:", s["clause"]))
    obligations = [
        "Act honestly in all matters concerning the Fund (s 52(2)(a) SIS Act);",
        "Exercise care, skill, and diligence that a prudent person would exercise (s 52(2)(b) SIS Act);",
        "Act in the best financial interests of the Members (s 52(2)(c) SIS Act);",
        "Keep Member and Trustee assets strictly separate (s 52(2)(d) SIS Act);",
        "Formulate, review regularly, and give effect to an investment strategy (s 52(6) SIS Act);",
        "Maintain adequate records and accounts for the Fund;",
        "Lodge the annual SMSF return with the ATO;",
        "Appoint an approved SMSF auditor to audit the Fund annually (s 35C SIS Act);",
        "Not lend money to, or provide financial assistance to, a Member or relative (s 65 SIS Act);",
        "Comply with the in-house asset rules (Part 8 of the SIS Act);",
    ]
    for i, ob in enumerate(obligations, 1):
        el(Paragraph(f"({chr(96+i)}) {ob}", s["sub_clause"]))

    # ════════════════════════════════════════════
    # PART 4 — MEMBERSHIP
    # ════════════════════════════════════════════
    el(Paragraph("PART 4 — MEMBERSHIP", s["heading1"]))
    el(Paragraph(
        "4.1 A person may be admitted to membership of the Fund by the Trustee, "
        "provided that the total number of members does not exceed six (6) at any time, "
        "in compliance with section 17A of the SIS Act.", s["clause"]
    ))
    el(Paragraph(
        "4.2 Each Member must consent in writing to becoming a member and must "
        "provide their Tax File Number.", s["clause"]
    ))
    el(Paragraph(
        "4.3 A Member ceases to be a member when all benefits have been paid, "
        "rolled over, or transferred from the Fund.", s["clause"]
    ))

    # ════════════════════════════════════════════
    # PART 5 — CONTRIBUTIONS
    # ════════════════════════════════════════════
    el(Paragraph("PART 5 — CONTRIBUTIONS AND ROLLOVERS", s["heading1"]))
    el(Paragraph(
        "5.1 The Trustee may accept contributions and rollovers into the Fund in "
        "accordance with sections 62-65 of the SIS Act and the contribution "
        "acceptance rules in the SIS Regulations.", s["clause"]
    ))
    el(Paragraph(
        "5.2 The Trustee must not accept a contribution unless "
        "it is permitted under the SIS Act and SIS Regulations, including "
        "compliance with contribution caps.", s["clause"]
    ))

    # ════════════════════════════════════════════
    # PART 6 — INVESTMENT
    # ════════════════════════════════════════════
    el(Paragraph("PART 6 — INVESTMENT STRATEGY AND POWERS", s["heading1"]))
    el(Paragraph(
        "6.1 The Trustee must formulate, review at least annually, and give "
        "effect to an investment strategy that has regard to:", s["clause"]
    ))
    factors = [
        "the risk and likely return from investments, having regard to the Fund's objectives;",
        "the composition of the Fund's investments as a whole, including diversification;",
        "the liquidity of the Fund's investments, having regard to expected cash flow requirements;",
        "the ability of the Fund to discharge its existing and prospective liabilities;",
        "the insurance needs of each Member, including death and total permanent disability;",
    ]
    for i, f in enumerate(factors, 1):
        el(Paragraph(f"({chr(96+i)}) {f}", s["sub_clause"]))

    el(Paragraph(
        "6.2 <b>Investment Powers.</b> Subject to the SIS Act and the investment "
        "strategy, the Trustee may invest in any form of investment, including "
        "but not limited to: listed and unlisted shares, managed funds, real "
        "property, fixed interest, cash, cryptocurrency (if permitted), and "
        "limited recourse borrowing arrangements (LRBAs) under section 67A "
        "of the SIS Act.", s["clause"]
    ))

    # ════════════════════════════════════════════
    # PART 7 — BENEFITS
    # ════════════════════════════════════════════
    el(PageBreak())
    el(Paragraph("PART 7 — PAYMENT OF BENEFITS", s["heading1"]))
    el(Paragraph(
        "7.1 Benefits shall only be paid to a Member upon the satisfaction of a "
        "condition of release as specified in Schedule 1 of the SIS Regulations.",
        s["clause"]
    ))
    el(Paragraph(
        "7.2 Benefits may be paid as a lump sum, an account-based pension (income "
        "stream), or a combination of both, at the election of the Member.", s["clause"]
    ))
    el(Paragraph("7.3 <b>Death Benefits.</b> Upon the death of a Member:", s["clause"]))
    el(Paragraph(
        "(a) If a valid Binding Death Benefit Nomination exists, the Trustee must "
        "pay the Member's benefits to the nominated beneficiary(ies);", s["sub_clause"]
    ))
    el(Paragraph(
        "(b) If a reversionary pension is in place, the pension continues to the "
        "reversionary beneficiary;", s["sub_clause"]
    ))
    el(Paragraph(
        "(c) Otherwise, the Trustee shall exercise discretion in determining the "
        "recipient(s), limited to SIS dependants and the Member's legal personal "
        "representative.", s["sub_clause"]
    ))

    # ════════════════════════════════════════════
    # PART 8 — WINDING UP
    # ════════════════════════════════════════════
    el(Paragraph("PART 8 — WINDING UP", s["heading1"]))
    el(Paragraph(
        "8.1 The Trustee may wind up the Fund at any time by resolution. Upon "
        "winding up, the Trustee shall:", s["clause"]
    ))
    el(Paragraph("(a) discharge all liabilities of the Fund;", s["sub_clause"]))
    el(Paragraph("(b) pay or rollover all Member benefits in accordance with the SIS Act;", s["sub_clause"]))
    el(Paragraph("(c) lodge a final SMSF annual return with the ATO;", s["sub_clause"]))
    el(Paragraph("(d) notify the ATO of the Fund's wind-up.", s["sub_clause"]))

    # ════════════════════════════════════════════
    # PART 9 — AMENDMENT & GOVERNING LAW
    # ════════════════════════════════════════════
    el(Paragraph("PART 9 — AMENDMENT AND GOVERNING LAW", s["heading1"]))
    el(Paragraph(
        "9.1 The Trustee may amend this Deed by supplemental deed, provided that "
        "no amendment shall cause the Fund to fail to comply with the SIS Act or "
        "to cease to be a complying superannuation fund.", s["clause"]
    ))
    el(Paragraph(
        f"9.2 This Deed is governed by the laws of <b>{state}</b>, "
        f"Commonwealth of Australia.", s["clause"]
    ))

    # ════════════════════════════════════════════
    # SCHEDULES
    # ════════════════════════════════════════════
    el(PageBreak())
    el(Paragraph("SCHEDULES", s["title"]))
    el(gold_rule())

    # Schedule 1 — Fund Details
    el(Paragraph("SCHEDULE 1 — FUND AND MEMBER DETAILS", s["heading1"]))
    sched_rows = [
        ("Fund Name:", fund_name),
        ("Trustee Type:", trustee_type),
        ("Establishment Date:", timestamp.strftime("%d %B %Y")),
        ("Jurisdiction:", f"{state}, Australia"),
    ]
    if corporate_company_name and trustee_type.lower().startswith("corporate"):
        sched_rows.append(("Corporate Trustee:", corporate_company_name))
    el(detail_table(sched_rows, s))

    el(Paragraph("Members", s["heading2"]))
    for i, member in enumerate(member_list, 1):
        el(Paragraph(f"{i}. {member}", s["schedule_item"]))

    # ════════════════════════════════════════════
    # EXECUTION
    # ════════════════════════════════════════════
    el(PageBreak())
    el(Paragraph("EXECUTION", s["title"]))
    el(gold_rule())
    el(Paragraph(
        "EXECUTED AS A DEED on the ______ day of __________________ 20______",
        s["body_bold"]
    ))

    if trustee_type.lower().startswith("corporate") and corporate_company_name:
        el(Paragraph(f"Signed for and on behalf of {corporate_company_name}", s["heading2"]))
        for member in member_list:
            elements.extend(signature_block(member, "Director", s))
    else:
        for member in member_list:
            el(Paragraph(f"Member / Trustee", s["heading2"]))
            elements.extend(signature_block(member, "Member/Trustee", s))

    elements.extend(disclaimer_block(s))

    # ════════════════════════════════════════════
    # BUILD
    # ════════════════════════════════════════════
    doc.build(elements, onFirstPage=first_page, onLaterPages=later_pages)
    logger.success(f"📄 SMSF Deed PDF generated: {filepath}")

    return {
        "documentId": doc_id,
        "filePath": str(filepath),
        "fileName": filename,
        "status": "GENERATED",
        "price": 79.95,
        "documentType": "SMSF Trust Deed",
        "fundName": fund_name,
        "trusteeType": trustee_type,
    }
