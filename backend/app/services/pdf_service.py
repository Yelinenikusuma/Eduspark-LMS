import io
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.pdfgen import canvas

from app.config import settings

NAVY = colors.HexColor("#123B78")
DARK_NAVY = colors.HexColor("#092D63")
ORANGE = colors.HexColor("#F59A00")
LIGHT_BG = colors.HexColor("#F5F7FB")
TEXT_DARK = colors.HexColor("#172033")
TEXT_MUTED = colors.HexColor("#64748B")


def build_certificate_pdf(
    *,
    certificate_code: str,
    student_name: str,
    student_code: str | None,
    course_title: str,
    batch_label: str | None,
    grade: str,
    issued_at: datetime,
) -> bytes:
    buf = io.BytesIO()
    width, height = landscape(A4)
    c = canvas.Canvas(buf, pagesize=(width, height))

    # Background
    c.setFillColor(LIGHT_BG)
    c.rect(0, 0, width, height, fill=1, stroke=0)

    # Inner white card
    margin = 1.2 * cm
    c.setFillColor(colors.white)
    c.rect(margin, margin, width - 2 * margin, height - 2 * margin, fill=1, stroke=0)

    # Borders
    c.setStrokeColor(NAVY)
    c.setLineWidth(5)
    c.rect(margin, margin, width - 2 * margin, height - 2 * margin, fill=0, stroke=1)
    c.setStrokeColor(ORANGE)
    c.setLineWidth(2)
    c.rect(
        margin + 10,
        margin + 10,
        width - 2 * margin - 20,
        height - 2 * margin - 20,
        fill=0,
        stroke=1,
    )

    # Top accent bar
    c.setFillColor(NAVY)
    c.rect(margin + 10, height - margin - 28, width - 2 * margin - 20, 18, fill=1, stroke=0)
    c.setFillColor(ORANGE)
    c.rect(margin + 10, height - margin - 34, width - 2 * margin - 20, 6, fill=1, stroke=0)

    # Official Logo if present
    y_top = height - 4.2 * cm
    if settings.LOGO_PATH.exists():
        try:
            c.drawImage(
                str(settings.LOGO_PATH),
                width / 2 - 2.6 * cm,
                y_top - 0.8 * cm,
                width=5.2 * cm,
                height=2.2 * cm,
                preserveAspectRatio=True,
                mask="auto",
            )
            y_top -= 1.6 * cm
        except Exception:
            pass

    c.setFillColor(DARK_NAVY)
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(width / 2, y_top, "EDUSPARK  •  LEARN. GROW. SHINE.")

    c.setFillColor(ORANGE)
    c.setFont("Helvetica-Bold", 34)
    c.drawCentredString(width / 2, y_top - 1.5 * cm, "CERTIFICATE OF COMPLETION")

    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 13)
    c.drawCentredString(width / 2, y_top - 2.5 * cm, "This is proudly presented to")

    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 30)
    c.drawCentredString(width / 2, y_top - 3.9 * cm, student_name)

    # Underline
    c.setStrokeColor(ORANGE)
    c.setLineWidth(1.5)
    c.line(width / 2 - 6 * cm, y_top - 4.2 * cm, width / 2 + 6 * cm, y_top - 4.2 * cm)

    id_line = f"Student ID: {student_code}" if student_code else "EduSpark Verified Learner"
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 11)
    c.drawCentredString(width / 2, y_top - 4.9 * cm, id_line)

    c.setFillColor(TEXT_DARK)
    c.setFont("Helvetica", 13)
    c.drawCentredString(
        width / 2,
        y_top - 5.9 * cm,
        "for successfully completing the training program",
    )

    c.setFillColor(DARK_NAVY)
    c.setFont("Helvetica-Bold", 21)
    c.drawCentredString(width / 2, y_top - 7.0 * cm, course_title)

    meta_parts = [f"Grade: {grade}"]
    if batch_label:
        meta_parts.insert(0, f"Batch: {batch_label}")
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 12)
    c.drawCentredString(width / 2, y_top - 7.9 * cm, "  |  ".join(meta_parts))

    # Footer signatures
    sig_y = margin + 2.5 * cm
    c.setStrokeColor(NAVY)
    c.setLineWidth(1)
    c.line(margin + 2.5 * cm, sig_y, margin + 8.5 * cm, sig_y)
    c.setFillColor(DARK_NAVY)
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(margin + 5.5 * cm, sig_y - 0.5 * cm, "Kusuma")
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 9.5)
    c.drawCentredString(margin + 5.5 * cm, sig_y - 0.95 * cm, "Super Admin, EduSpark")

    c.line(width - margin - 8.5 * cm, sig_y, width - margin - 2.5 * cm, sig_y)
    c.setFillColor(DARK_NAVY)
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(
        width - margin - 5.5 * cm,
        sig_y - 0.5 * cm,
        issued_at.strftime("%d %B %Y"),
    )
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 9.5)
    c.drawCentredString(width - margin - 5.5 * cm, sig_y - 0.95 * cm, "Date of Issue")

    # Verification code
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 9.5)
    c.drawCentredString(
        width / 2,
        margin + 0.85 * cm,
        f"Certificate ID: {certificate_code}   •   Verify at EduSpark Certificate Portal",
    )

    c.showPage()
    c.save()
    return buf.getvalue()


def build_resume_pdf(*, student_name: str, data: dict) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "Title",
        parent=styles["Heading1"],
        fontSize=22,
        textColor=NAVY,
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "Sub", parent=styles["Normal"], fontSize=9.5, textColor=TEXT_MUTED, spaceAfter=10
    )
    sec_style = ParagraphStyle(
        "Sec",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=DARK_NAVY,
        spaceBefore=12,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["Normal"], fontSize=10, textColor=TEXT_DARK, leading=14
    )

    personal = data.get("personal") or {}
    full_name = personal.get("full_name") or student_name
    contact_items = [
        x
        for x in [
            personal.get("email"),
            personal.get("phone"),
            personal.get("location"),
            personal.get("linkedin"),
            personal.get("github"),
        ]
        if x
    ]

    story = [
        Paragraph(full_name, title_style),
        Paragraph("  |  ".join(contact_items) or "EduSpark Candidate", sub_style),
        HRFlowable(width="100%", thickness=2, color=ORANGE, spaceAfter=8),
    ]

    if personal.get("summary"):
        story.append(Paragraph("PROFESSIONAL SUMMARY", sec_style))
        story.append(Paragraph(str(personal["summary"]), body_style))

    skills = data.get("skills") or []
    if skills:
        story.append(Paragraph("TECHNICAL SKILLS", sec_style))
        skill_text = ", ".join(skills) if isinstance(skills, list) else str(skills)
        story.append(Paragraph(skill_text, body_style))

    education = data.get("education") or []
    if education:
        story.append(Paragraph("EDUCATION", sec_style))
        for edu in education:
            if isinstance(edu, dict):
                line = f"<b>{edu.get('degree', '')}</b> — {edu.get('institution', '')} ({edu.get('year', '')})"
                if edu.get("score"):
                    line += f" | {edu['score']}"
                story.append(Paragraph(line, body_style))
            else:
                story.append(Paragraph(str(edu), body_style))
            story.append(Spacer(1, 3))

    projects = data.get("projects") or []
    if projects:
        story.append(Paragraph("PROJECTS", sec_style))
        for proj in projects:
            if isinstance(proj, dict):
                header = f"<b>{proj.get('title', 'Project')}</b>"
                if proj.get("tech"):
                    header += f" <i>({proj['tech']})</i>"
                story.append(Paragraph(header, body_style))
                if proj.get("description"):
                    story.append(Paragraph(str(proj["description"]), body_style))
            else:
                story.append(Paragraph(str(proj), body_style))
            story.append(Spacer(1, 4))

    internships = data.get("internships") or []
    if internships:
        story.append(Paragraph("INTERNSHIPS & EXPERIENCE", sec_style))
        for item in internships:
            if isinstance(item, dict):
                story.append(
                    Paragraph(
                        f"<b>{item.get('role', '')}</b> — {item.get('company', '')} ({item.get('duration', '')})",
                        body_style,
                    )
                )
                if item.get("description"):
                    story.append(Paragraph(str(item["description"]), body_style))
            else:
                story.append(Paragraph(str(item), body_style))
            story.append(Spacer(1, 4))

    certs = data.get("certifications") or []
    if certs:
        story.append(Paragraph("CERTIFICATIONS", sec_style))
        for cert in certs:
            txt = cert if isinstance(cert, str) else f"{cert.get('name', '')} ({cert.get('issuer', '')})"
            story.append(Paragraph(f"• {txt}", body_style))

    achievements = data.get("achievements") or []
    if achievements:
        story.append(Paragraph("ACHIEVEMENTS", sec_style))
        for ach in achievements:
            story.append(Paragraph(f"• {ach}", body_style))

    doc.build(story)
    return buf.getvalue()


def build_report_pdf(*, title: str, subtitle: str, headers: list[str], rows: list[list]) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=1.2 * cm,
        rightMargin=1.2 * cm,
        topMargin=1.2 * cm,
        bottomMargin=1.2 * cm,
    )
    styles = getSampleStyleSheet()
    story = []
    if settings.LOGO_PATH.exists():
        try:
            story.append(Image(str(settings.LOGO_PATH), width=3.2 * cm, height=1.2 * cm))
        except Exception:
            pass
    story.append(
        Paragraph(
            f"<font color='#123B78'><b>EduSpark</b></font> — {title}",
            styles["Heading1"],
        )
    )
    story.append(Paragraph(subtitle, styles["Normal"]))
    story.append(Spacer(1, 10))

    table_data = [headers] + [[str(c if c is not None else "") for c in r] for r in rows]
    tbl = Table(table_data, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9.5),
                ("FONTSIZE", (0, 1), (-1, -1), 8.5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tbl)
    doc.build(story)
    return buf.getvalue()
