"""
Tax Compass — Production PDF Base Classes

ReportLab-based professional legal document renderer.
Provides consistent branding, typography, and layout
for all Compass AI generated legal documents.
"""

import uuid
from datetime import datetime
from pathlib import Path
from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, cm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether,
)
from reportlab.platypus.flowables import Flowable
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from loguru import logger


# ── Output directory ──
PDF_DIR = Path(__file__).resolve().parent.parent.parent / "generated_pdfs"
PDF_DIR.mkdir(exist_ok=True)

# ── Brand colours ──
NAVY = HexColor("#1B2A4A")
DARK_BLUE = HexColor("#2C3E6B")
ACCENT_BLUE = HexColor("#3B5998")
GOLD = HexColor("#C5963A")
LIGHT_GOLD = HexColor("#F5EFE0")
LIGHT_GREY = HexColor("#F4F5F7")
MID_GREY = HexColor("#8C8C8C")
DARK_TEXT = HexColor("#1A1A1A")
RULE_GREY = HexColor("#D0D0D0")
WHITE = HexColor("#FFFFFF")


def generate_doc_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


# ──────────────────────────────────────────────
# Custom flowable: coloured banner bar
# ──────────────────────────────────────────────
class BannerBar(Flowable):
    """Full-width coloured rectangle."""
    def __init__(self, width, height, color):
        super().__init__()
        self.width = width
        self.height = height
        self.color = color

    def draw(self):
        self.canv.setFillColor(self.color)
        self.canv.rect(0, 0, self.width, self.height, fill=1, stroke=0)


# ──────────────────────────────────────────────
# Paragraph styles for legal documents
# ──────────────────────────────────────────────
def get_legal_styles():
    """Return a dict of ParagraphStyles for legal deed rendering."""
    base = getSampleStyleSheet()
    s = {}

    s["title"] = ParagraphStyle(
        "DeedTitle", parent=base["Title"],
        fontName="Helvetica-Bold", fontSize=22, leading=28,
        textColor=NAVY, alignment=TA_CENTER, spaceAfter=2*mm,
    )
    s["subtitle"] = ParagraphStyle(
        "DeedSubtitle", parent=base["Normal"],
        fontName="Helvetica", fontSize=11, leading=14,
        textColor=ACCENT_BLUE, alignment=TA_CENTER, spaceAfter=4*mm,
    )
    s["heading1"] = ParagraphStyle(
        "H1", parent=base["Heading1"],
        fontName="Helvetica-Bold", fontSize=13, leading=18,
        textColor=NAVY, spaceBefore=6*mm, spaceAfter=2.5*mm,
        borderWidth=0, borderPadding=0,
    )
    s["heading2"] = ParagraphStyle(
        "H2", parent=base["Heading2"],
        fontName="Helvetica-Bold", fontSize=11, leading=15,
        textColor=DARK_BLUE, spaceBefore=4*mm, spaceAfter=2*mm,
    )
    s["heading3"] = ParagraphStyle(
        "H3", parent=base["Heading3"],
        fontName="Helvetica-Bold", fontSize=10, leading=13,
        textColor=ACCENT_BLUE, spaceBefore=3*mm, spaceAfter=1.5*mm,
    )
    s["body"] = ParagraphStyle(
        "DeedBody", parent=base["Normal"],
        fontName="Helvetica", fontSize=9.5, leading=14,
        textColor=DARK_TEXT, alignment=TA_JUSTIFY,
        spaceBefore=1*mm, spaceAfter=2*mm,
    )
    s["body_bold"] = ParagraphStyle(
        "DeedBodyBold", parent=s["body"],
        fontName="Helvetica-Bold",
    )
    s["clause"] = ParagraphStyle(
        "Clause", parent=s["body"],
        leftIndent=8*mm, spaceBefore=1.5*mm, spaceAfter=1.5*mm,
    )
    s["sub_clause"] = ParagraphStyle(
        "SubClause", parent=s["body"],
        leftIndent=16*mm, spaceBefore=1*mm, spaceAfter=1*mm,
        fontSize=9, leading=13,
    )
    s["schedule_item"] = ParagraphStyle(
        "ScheduleItem", parent=s["body"],
        leftIndent=8*mm, fontSize=9.5,
    )
    s["footer"] = ParagraphStyle(
        "Footer", parent=base["Normal"],
        fontName="Helvetica", fontSize=7, leading=9,
        textColor=MID_GREY, alignment=TA_CENTER,
    )
    s["disclaimer"] = ParagraphStyle(
        "Disclaimer", parent=base["Normal"],
        fontName="Helvetica-Oblique", fontSize=7.5, leading=10,
        textColor=MID_GREY, alignment=TA_JUSTIFY,
        spaceBefore=6*mm,
    )
    s["sig_label"] = ParagraphStyle(
        "SigLabel", parent=base["Normal"],
        fontName="Helvetica", fontSize=8.5, leading=11,
        textColor=MID_GREY,
    )
    s["field_label"] = ParagraphStyle(
        "FieldLabel", parent=base["Normal"],
        fontName="Helvetica-Bold", fontSize=9, leading=12,
        textColor=DARK_BLUE,
    )
    s["field_value"] = ParagraphStyle(
        "FieldValue", parent=base["Normal"],
        fontName="Helvetica", fontSize=9.5, leading=13,
        textColor=DARK_TEXT,
    )
    s["recital"] = ParagraphStyle(
        "Recital", parent=s["body"],
        fontName="Helvetica-Oblique", leftIndent=8*mm,
    )
    return s


# ──────────────────────────────────────────────
# Header / Footer callbacks
# ──────────────────────────────────────────────
def _make_header_footer(doc_type: str, doc_id: str, timestamp: datetime):
    """Return (onFirstPage, onLaterPages) callables for SimpleDocTemplate."""
    page_w, page_h = A4

    def _first_page(canvas, doc):
        canvas.saveState()
        # Top navy bar
        canvas.setFillColor(NAVY)
        canvas.rect(0, page_h - 12*mm, page_w, 12*mm, fill=1, stroke=0)
        # Gold accent line
        canvas.setFillColor(GOLD)
        canvas.rect(0, page_h - 13*mm, page_w, 1*mm, fill=1, stroke=0)
        # Header text
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawString(15*mm, page_h - 8.5*mm, "TAX COMPASS")
        canvas.setFont("Helvetica", 7.5)
        canvas.drawRightString(page_w - 15*mm, page_h - 8.5*mm, doc_type.upper())
        # Footer
        canvas.setFillColor(RULE_GREY)
        canvas.rect(15*mm, 12*mm, page_w - 30*mm, 0.3*mm, fill=1, stroke=0)
        canvas.setFillColor(MID_GREY)
        canvas.setFont("Helvetica", 6.5)
        canvas.drawString(15*mm, 8*mm, f"Document: {doc_id}")
        canvas.drawCentredString(page_w / 2, 8*mm,
            f"Generated: {timestamp.strftime('%d %B %Y')}")
        canvas.drawRightString(page_w - 15*mm, 8*mm,
            f"Page {canvas.getPageNumber()}")
        # Confidential watermark line
        canvas.setFont("Helvetica-Oblique", 5.5)
        canvas.drawCentredString(page_w / 2, 4*mm,
            "CONFIDENTIAL — Prepared by Compass AI  |  "
            "This document does not constitute legal advice")
        canvas.restoreState()

    def _later_pages(canvas, doc):
        canvas.saveState()
        # Thin top bar
        canvas.setFillColor(NAVY)
        canvas.rect(0, page_h - 6*mm, page_w, 6*mm, fill=1, stroke=0)
        canvas.setFillColor(GOLD)
        canvas.rect(0, page_h - 6.5*mm, page_w, 0.5*mm, fill=1, stroke=0)
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(15*mm, page_h - 4.5*mm, f"TAX COMPASS  ·  {doc_type}")
        canvas.drawRightString(page_w - 15*mm, page_h - 4.5*mm, doc_id)
        # Footer
        canvas.setFillColor(RULE_GREY)
        canvas.rect(15*mm, 12*mm, page_w - 30*mm, 0.3*mm, fill=1, stroke=0)
        canvas.setFillColor(MID_GREY)
        canvas.setFont("Helvetica", 6.5)
        canvas.drawCentredString(page_w / 2, 8*mm,
            f"Page {canvas.getPageNumber()}")
        canvas.setFont("Helvetica-Oblique", 5.5)
        canvas.drawCentredString(page_w / 2, 4*mm,
            "CONFIDENTIAL — Prepared by Compass AI")
        canvas.restoreState()

    return _first_page, _later_pages


def build_doc(filename: str, doc_type: str, doc_id: str, timestamp: datetime):
    """Create a SimpleDocTemplate with Compass branding."""
    filepath = PDF_DIR / filename
    first_page, later_pages = _make_header_footer(doc_type, doc_id, timestamp)
    doc = SimpleDocTemplate(
        str(filepath),
        pagesize=A4,
        topMargin=22*mm,
        bottomMargin=20*mm,
        leftMargin=18*mm,
        rightMargin=18*mm,
        title=f"{doc_type} — {doc_id}",
        author="Tax Compass — Compass AI",
    )
    return doc, filepath, first_page, later_pages


# ──────────────────────────────────────────────
# Reusable building blocks
# ──────────────────────────────────────────────
def gold_rule():
    return HRFlowable(width="100%", thickness=0.5, color=GOLD, spaceAfter=3*mm)

def grey_rule():
    return HRFlowable(width="100%", thickness=0.3, color=RULE_GREY, spaceAfter=2*mm)

def detail_table(rows: list, styles_dict: dict, col_widths=None):
    """Render a two-column label/value table with alternating row shading."""
    s = styles_dict
    data = []
    for label, value in rows:
        data.append([
            Paragraph(label, s["field_label"]),
            Paragraph(str(value), s["field_value"]),
        ])
    if not col_widths:
        col_widths = [55*mm, 119*mm]
    t = Table(data, colWidths=col_widths, hAlign="LEFT")
    style_cmds = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (0, -1), 4),
        ("LEFTPADDING", (1, 0), (1, -1), 8),
    ]
    for i in range(len(data)):
        if i % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, i), (-1, i), LIGHT_GREY))
    t.setStyle(TableStyle(style_cmds))
    return t


def signature_block(name: str, role: str, styles_dict: dict):
    """Render a signature block with line and labels."""
    s = styles_dict
    elements = [
        Spacer(1, 12*mm),
        HRFlowable(width="45%", thickness=0.5, color=DARK_TEXT, spaceAfter=1*mm),
        Paragraph(f"Signature of {role}", s["sig_label"]),
        Spacer(1, 3*mm),
        Paragraph(f"<b>Name:</b> {name}", s["field_value"]),
        Spacer(1, 6*mm),
        HRFlowable(width="30%", thickness=0.5, color=DARK_TEXT, spaceAfter=1*mm),
        Paragraph("Date", s["sig_label"]),
        Spacer(1, 4*mm),
        HRFlowable(width="30%", thickness=0.5, color=DARK_TEXT, spaceAfter=1*mm),
        Paragraph("Witness Signature", s["sig_label"]),
        Spacer(1, 3*mm),
        HRFlowable(width="30%", thickness=0.5, color=DARK_TEXT, spaceAfter=1*mm),
        Paragraph("Witness Name (print)", s["sig_label"]),
        grey_rule(),
    ]
    return elements


def disclaimer_block(styles_dict: dict):
    s = styles_dict
    return [
        Spacer(1, 8*mm),
        grey_rule(),
        Paragraph(
            "<b>IMPORTANT NOTICE:</b> This document has been prepared by Compass AI "
            "as a draft for review purposes. It does not constitute executed legal "
            "documentation and should not be relied upon as a binding legal instrument. "
            "This document must be reviewed, finalised, and executed under the supervision "
            "of a qualified Australian legal practitioner before it has any legal effect. "
            "Tax Compass Pty Ltd and its AI systems accept no liability for any loss or "
            "damage arising from reliance on this draft document. All parties should obtain "
            "independent legal and taxation advice before acting on any information contained herein.",
            s["disclaimer"],
        ),
    ]
