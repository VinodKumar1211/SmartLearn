from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


BASE_DIR = Path(__file__).resolve().parent.parent
MANUAL_PATH = BASE_DIR / "USER_MANUAL.md"
OUTPUT_PATH = BASE_DIR / "docs" / "SmartLearn-User-Manual.pdf"
SCREENSHOT_DIR = BASE_DIR / "docs" / "screenshots"


def header_footer(canvas, document):
    canvas.saveState()
    width, height = A4
    canvas.setFillColor(colors.HexColor("#2563eb"))
    canvas.rect(0, height - 14 * mm, width, 14 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 10)
    canvas.drawString(18 * mm, height - 9 * mm, "SmartLearn User Manual")
    canvas.setFillColor(colors.HexColor("#64748b"))
    canvas.setFont("Helvetica", 8)
    canvas.drawString(18 * mm, 10 * mm, "SmartLearn - AI Powered E-Learning Platform")
    canvas.drawRightString(width - 18 * mm, 10 * mm, f"Page {document.page}")
    canvas.restoreState()


def clean_markdown(text):
    text = text.replace("**", "")
    text = text.replace("`", "")
    text = text.replace("- https://", "https://")
    return text


def build_pdf():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CoverTitle", parent=styles["Title"], fontName="Helvetica-Bold",
                              fontSize=30, leading=36, textColor=colors.HexColor("#1e3a8a"), alignment=TA_CENTER,
                              spaceAfter=12))
    styles.add(ParagraphStyle(name="CoverSub", parent=styles["Normal"], fontSize=12, leading=18,
                              textColor=colors.HexColor("#475569"), alignment=TA_CENTER))
    styles.add(ParagraphStyle(name="ManualH1", parent=styles["Heading1"], fontName="Helvetica-Bold",
                              fontSize=20, leading=24, textColor=colors.HexColor("#1e40af"), spaceBefore=8, spaceAfter=10))
    styles.add(ParagraphStyle(name="ManualH2", parent=styles["Heading2"], fontName="Helvetica-Bold",
                              fontSize=14, leading=18, textColor=colors.HexColor("#1e40af"), spaceBefore=10, spaceAfter=6))
    styles.add(ParagraphStyle(name="ManualBody", parent=styles["BodyText"], fontName="Helvetica",
                              fontSize=9.5, leading=14, textColor=colors.HexColor("#1e293b"), spaceAfter=5))
    styles.add(ParagraphStyle(name="ManualBullet", parent=styles["BodyText"], fontName="Helvetica",
                              fontSize=9.5, leading=14, leftIndent=12, firstLineIndent=-8,
                              textColor=colors.HexColor("#1e293b"), spaceAfter=3))

    document = SimpleDocTemplate(str(OUTPUT_PATH), pagesize=A4,
                                 rightMargin=18 * mm, leftMargin=18 * mm,
                                 topMargin=22 * mm, bottomMargin=18 * mm,
                                 title="SmartLearn User Manual",
                                 author="SmartLearn")
    story = []

    story.append(Spacer(1, 35 * mm))
    story.append(Paragraph("SmartLearn", styles["CoverTitle"]))
    story.append(Paragraph("AI Powered E-Learning Platform", styles["CoverSub"]))
    story.append(Spacer(1, 12 * mm))
    story.append(Paragraph("Complete User Manual", styles["CoverSub"]))
    story.append(Spacer(1, 28 * mm))

    public_url = "https://smartlearn-3ee0.onrender.com"
    cover_data = [
        ["Public website", public_url],
        ["GitHub repository", "https://github.com/VinodKumar1211/SmartLearn"],
        ["Demo roles", "Admin, Teacher, Student, Parent"],
        ["Course coverage", "Class 1-12, Bachelor, Postgraduate, Professional"],
    ]
    cover_table = Table(cover_data, colWidths=[38 * mm, 118 * mm])
    cover_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e0e7ff")),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1e293b")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(cover_table)
    story.append(PageBreak())

    lines = MANUAL_PATH.read_text(encoding="utf-8").splitlines()
    in_code = False

    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            story.append(Paragraph(clean_markdown(line[3:].strip()), styles["ManualH1"]))
        elif line.startswith("### "):
            story.append(Paragraph(clean_markdown(line[4:].strip()), styles["ManualH2"]))
        elif line.startswith("!["):
            start = line.find("(")
            end = line.rfind(")")
            if start >= 0 and end >= 0:
                rel = line[start + 1:end]
                image_path = (BASE_DIR / rel).resolve()
                if image_path.exists():
                    image = Image(str(image_path), width=160 * mm, height=95 * mm)
                    story.append(Spacer(1, 4 * mm))
                    story.append(KeepTogether([image, Spacer(1, 4 * mm)]))
        elif line.startswith("```"):
            in_code = not in_code
            if not in_code:
                story.append(Spacer(1, 2 * mm))
        elif in_code:
            story.append(Paragraph(clean_markdown(line).replace(" ", "&nbsp;"), styles["ManualBody"]))
        elif line.startswith("|"):
            table_rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row_line = lines[i].strip()
                cells = [clean_markdown(cell.strip()) for cell in row_line.strip("|").split("|")]
                if not all(set(cell) <= set("-: ") for cell in cells):
                    table_rows.append(cells)
                i += 1
            if table_rows:
                widths = [38 * mm, 38 * mm, 30 * mm, 30 * mm, 24 * mm] if len(table_rows[0]) == 5 else [40 * mm] * len(table_rows[0])
                table_data = [[Paragraph(cell, styles["ManualBody"]) for cell in row] for row in table_rows]
                pdf_table = Table(table_data, colWidths=widths, repeatRows=1)
                pdf_table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]))
                story.append(Spacer(1, 3 * mm))
                story.append(pdf_table)
                story.append(Spacer(1, 4 * mm))
            continue
        elif line.startswith("-"):
            text = clean_markdown(line.lstrip("- ").strip())
            story.append(Paragraph("• " + text, styles["ManualBullet"]))
        elif line.startswith("1.") or line.startswith("2.") or line.startswith("3."):
            story.append(Paragraph(clean_markdown(line), styles["ManualBullet"]))
        elif line.startswith("---"):
            story.append(Spacer(1, 3 * mm))
        else:
            story.append(Paragraph(clean_markdown(line), styles["ManualBody"]))
        i += 1

    document.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    print(OUTPUT_PATH)


if __name__ == "__main__":
    build_pdf()
