from pathlib import Path
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    Preformatted,
)


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "AI汇率预测模块_TRD.md"
OUTPUT = ROOT / "docs" / "AI汇率预测模块_TRD.pdf"


def register_fonts():
    font_path = "/System/Library/Fonts/STHeiti Medium.ttc"
    if Path(font_path).exists():
        pdfmetrics.registerFont(TTFont("CNBase", font_path))
        pdfmetrics.registerFont(TTFont("CNBold", font_path))
    else:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        pdfmetrics.registerFont(UnicodeCIDFont("HeiseiKakuGo-W5"))


def make_styles():
    styles = getSampleStyleSheet()
    base = "CNBase"
    bold = "CNBold"
    styles.add(
        ParagraphStyle(
            name="DocTitle",
            fontName=bold,
            fontSize=22,
            leading=30,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#0f172a"),
            spaceAfter=12,
        )
    )
    styles.add(
        ParagraphStyle(
            name="H1CN",
            fontName=bold,
            fontSize=16,
            leading=22,
            textColor=colors.HexColor("#0f766e"),
            spaceBefore=14,
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            name="H2CN",
            fontName=bold,
            fontSize=13,
            leading=19,
            textColor=colors.HexColor("#1e293b"),
            spaceBefore=10,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodyCN",
            fontName=base,
            fontSize=9.4,
            leading=15,
            alignment=TA_LEFT,
            textColor=colors.HexColor("#1f2937"),
            spaceAfter=5,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BulletCN",
            fontName=base,
            fontSize=9.2,
            leading=14,
            leftIndent=12,
            firstLineIndent=-8,
            textColor=colors.HexColor("#1f2937"),
            spaceAfter=3,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TableCN",
            fontName=base,
            fontSize=7.2,
            leading=10,
            textColor=colors.HexColor("#1f2937"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="CodeCN",
            fontName=base,
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#d1fae5"),
            backColor=colors.HexColor("#0f172a"),
            borderPadding=6,
        )
    )
    return styles


def escape(text):
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("`", "")
    )


def inline_format(text):
    text = escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return text


def parse_table(lines, start):
    table_lines = []
    index = start
    while index < len(lines) and lines[index].strip().startswith("|"):
        table_lines.append(lines[index].strip())
        index += 1

    rows = []
    for line in table_lines:
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if cells and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            continue
        rows.append(cells)
    return rows, index


def col_widths(rows, available_width):
    count = max(len(row) for row in rows)
    if count == 2:
        return [available_width * 0.26, available_width * 0.74]
    if count == 3:
        return [available_width * 0.22, available_width * 0.30, available_width * 0.48]
    if count == 4:
        return [available_width * 0.18, available_width * 0.30, available_width * 0.22, available_width * 0.30]
    if count == 5:
        return [available_width * 0.16, available_width * 0.25, available_width * 0.18, available_width * 0.15, available_width * 0.26]
    return [available_width / count] * count


def build_pdf():
    register_fonts()
    styles = make_styles()
    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="AI汇率预测模块技术需求文档",
    )
    story = []
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    in_code = False
    code_lines = []
    title_done = False
    index = 0

    while index < len(lines):
        raw = lines[index]
        line = raw.rstrip()

        if line.startswith("```"):
            if in_code:
                story.append(Preformatted("\n".join(code_lines), styles["CodeCN"]))
                story.append(Spacer(1, 6))
                code_lines = []
                in_code = False
            else:
                in_code = True
            index += 1
            continue

        if in_code:
            code_lines.append(line)
            index += 1
            continue

        stripped = line.strip()
        if not stripped:
            story.append(Spacer(1, 4))
            index += 1
            continue

        if stripped.startswith("|"):
            rows, index = parse_table(lines, index)
            if rows:
                data = [
                    [Paragraph(inline_format(cell), styles["TableCN"]) for cell in row]
                    for row in rows
                ]
                table = Table(
                    data,
                    colWidths=col_widths(rows, doc.width),
                    repeatRows=1 if len(rows) > 1 else 0,
                    hAlign="LEFT",
                )
                table.setStyle(
                    TableStyle(
                        [
                            ("FONTNAME", (0, 0), (-1, -1), "CNBase"),
                            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e0f2fe")),
                            ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 4),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                            ("TOPPADDING", (0, 0), (-1, -1), 4),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                        ]
                    )
                )
                story.append(table)
                story.append(Spacer(1, 7))
            continue

        if stripped.startswith("# "):
            if title_done:
                story.append(PageBreak())
            story.append(Paragraph(inline_format(stripped[2:]), styles["DocTitle"]))
            title_done = True
        elif stripped.startswith("## "):
            story.append(Paragraph(inline_format(stripped[3:]), styles["H1CN"]))
        elif stripped.startswith("### "):
            story.append(Paragraph(inline_format(stripped[4:]), styles["H2CN"]))
        elif stripped.startswith("- "):
            story.append(Paragraph("• " + inline_format(stripped[2:]), styles["BulletCN"]))
        else:
            story.append(Paragraph(inline_format(stripped), styles["BodyCN"]))
        index += 1

    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)


def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(colors.white)
    canvas.rect(0, 0, A4[0], A4[1], fill=1, stroke=0)
    canvas.setFont("CNBase", 8)
    canvas.setFillColor(colors.HexColor("#64748b"))
    canvas.drawRightString(A4[0] - 15 * mm, 8 * mm, f"第 {doc.page} 页")
    canvas.drawString(15 * mm, 8 * mm, "PricingDemo | AI汇率预测模块 TRD")
    canvas.restoreState()


if __name__ == "__main__":
    build_pdf()
    print(OUTPUT)
