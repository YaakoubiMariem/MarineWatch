"""Render the MarineWatch academic Markdown report as a paginated PDF."""

from pathlib import Path
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "reports" / "rapport_academique_marinewatch.md"
OUTPUT = ROOT / "reports" / "rapport_academique_marinewatch.pdf"
FONT_DIR = Path(r"C:\Windows\Fonts")


def inline_markup(text: str) -> str:
    text = escape(text)
    text = re.sub(r"`([^`]+)`", r"<font name='MWMono'>\1</font>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"<link href='\2' color='#126B78'>\1</link>", text)
    return text


def draw_page(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFillColor(colors.HexColor("#126B78"))
    canvas.rect(0, h - 8 * mm, w, 8 * mm, stroke=0, fill=1)
    canvas.setFont("MWBody", 8)
    canvas.setFillColor(colors.HexColor("#54616A"))
    canvas.drawString(20 * mm, 12 * mm, "MarineWatch | Rapport académique de projet")
    canvas.drawRightString(w - 20 * mm, 12 * mm, f"Page {doc.page}")
    canvas.restoreState()


def render():
    pdfmetrics.registerFont(TTFont("MWBody", str(FONT_DIR / "arial.ttf")))
    pdfmetrics.registerFont(TTFont("MWBold", str(FONT_DIR / "arialbd.ttf")))
    pdfmetrics.registerFont(TTFont("MWItalic", str(FONT_DIR / "ariali.ttf")))
    pdfmetrics.registerFont(TTFont("MWMono", str(FONT_DIR / "consola.ttf")))

    styles = getSampleStyleSheet()
    body = ParagraphStyle(
        "MWBodyStyle", parent=styles["BodyText"], fontName="MWBody", fontSize=9.2,
        leading=13.2, textColor=colors.HexColor("#25313A"), spaceAfter=6,
        alignment=TA_LEFT, splitLongWords=True,
    )
    h1 = ParagraphStyle(
        "MWH1", parent=body, fontName="MWBold", fontSize=22, leading=27,
        textColor=colors.HexColor("#103D4A"), spaceBefore=2, spaceAfter=13,
    )
    h2 = ParagraphStyle(
        "MWH2", parent=body, fontName="MWBold", fontSize=14, leading=18,
        textColor=colors.HexColor("#126B78"), spaceBefore=13, spaceAfter=7,
        keepWithNext=True,
    )
    h3 = ParagraphStyle(
        "MWH3", parent=body, fontName="MWBold", fontSize=10.5, leading=14,
        textColor=colors.HexColor("#126B78"), spaceBefore=8, spaceAfter=4,
        keepWithNext=True,
    )
    cell = ParagraphStyle("MWCell", parent=body, fontSize=7.3, leading=9.3, spaceAfter=0)
    head_cell = ParagraphStyle("MWHeadCell", parent=cell, fontName="MWBold", textColor=colors.white)
    code = ParagraphStyle(
        "MWCode", parent=body, fontName="MWMono", fontSize=7.8, leading=10.2,
        backColor=colors.HexColor("#F0F4F5"), borderPadding=6, spaceBefore=3, spaceAfter=7,
    )

    doc = BaseDocTemplate(
        str(OUTPUT), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
        topMargin=18 * mm, bottomMargin=20 * mm,
        title="MarineWatch — Rapport académique de projet",
        author="Équipe MarineWatch",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="main")
    doc.addPageTemplates([PageTemplate(id="MW", frames=frame, onPage=draw_page)])

    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    story = []
    i = 0
    in_code = False
    code_lines = []
    while i < len(lines):
        raw = lines[i]
        if raw.startswith("```"):
            if in_code:
                story.append(Paragraph("<br/>".join(inline_markup(x) for x in code_lines), code))
                in_code = False
                code_lines = []
            else:
                in_code = True
            i += 1
            continue
        if in_code:
            code_lines.append(raw or " ")
            i += 1
            continue
        if raw.startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].startswith("|"):
                table_lines.append(lines[i])
                i += 1
            matrix = []
            for row in table_lines:
                cells = [c.strip() for c in row.strip().strip("|").split("|")]
                if cells and all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in cells):
                    continue
                matrix.append(cells)
            if matrix:
                ncol = max(len(r) for r in matrix)
                data = []
                for ri, row in enumerate(matrix):
                    row += [""] * (ncol - len(row))
                    style = head_cell if ri == 0 else cell
                    data.append([Paragraph(inline_markup(v), style) for v in row])
                col_w = [doc.width / ncol] * ncol
                t = Table(data, colWidths=col_w, repeatRows=1, hAlign="LEFT")
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#126B78")),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#B9C8CC")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F7F8")]),
                ]))
                story.extend([t, Spacer(1, 5)])
            continue
        if not raw.strip() or raw.strip() == "---":
            i += 1
            continue
        if raw.startswith("# "):
            story.append(Paragraph(inline_markup(raw[2:]), h1))
        elif raw.startswith("## "):
            story.append(Paragraph(inline_markup(raw[3:]), h2))
        elif raw.startswith("### "):
            story.append(Paragraph(inline_markup(raw[4:]), h3))
        elif re.match(r"^\d+\. ", raw):
            story.append(Paragraph("• " + inline_markup(re.sub(r"^\d+\. ", "", raw)), body))
        elif raw.startswith("- "):
            story.append(Paragraph("• " + inline_markup(raw[2:]), body))
        else:
            story.append(Paragraph(inline_markup(raw), body))
        i += 1

    doc.build(story)
    print(OUTPUT)


if __name__ == "__main__":
    render()
