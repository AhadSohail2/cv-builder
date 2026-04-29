"""PDF export for generated CV using ReportLab."""

from __future__ import annotations

import io
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from backend.models.schemas import GeneratedCV


def _p(text: str, style: ParagraphStyle) -> Paragraph:
    safe = (text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return Paragraph(safe.replace("\n", "<br/>"), style)


def build_cv_pdf(cv: GeneratedCV) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "Title",
        parent=styles["Heading1"],
        fontSize=18,
        spaceAfter=6,
        textColor=colors.HexColor("#1a1a2e"),
    )
    heading = ParagraphStyle(
        "Section",
        parent=styles["Heading2"],
        fontSize=12,
        spaceBefore=12,
        spaceAfter=6,
        textColor=colors.HexColor("#16213e"),
    )
    body = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=10,
        leading=13,
        alignment=TA_JUSTIFY,
    )
    bullet_style = ParagraphStyle(
        "Bullet",
        parent=body,
        leftIndent=18,
        bulletIndent=8,
    )
    meta = ParagraphStyle("Meta", parent=styles["Normal"], fontSize=9, textColor=colors.grey)

    story: list[Any] = []
    contact = cv.contact or {}
    name = contact.get("name", "Resume")
    story.append(_p(name, title_style))
    line_parts = [
        contact.get("email", ""),
        contact.get("phone", ""),
        contact.get("location", ""),
    ]
    meta_line = " | ".join(p for p in line_parts if p)
    if contact.get("linkedin"):
        meta_line += (" | " if meta_line else "") + contact["linkedin"]
    if contact.get("website"):
        meta_line += (" | " if meta_line else "") + contact["website"]
    if meta_line:
        story.append(_p(meta_line, meta))
    story.append(Spacer(1, 0.15 * inch))

    story.append(_p("Summary", heading))
    story.append(_p(cv.professional_summary, body))
    story.append(Spacer(1, 0.08 * inch))

    story.append(_p("Skills", heading))
    skills_text = ", ".join(cv.skills_highlighted) if cv.skills_highlighted else ""
    story.append(_p(skills_text, body))
    story.append(Spacer(1, 0.08 * inch))

    story.append(_p("Experience", heading))
    for ex in cv.experience:
        header = f"<b>{ex.title}</b> — {ex.company}"
        if ex.start_date or ex.end_date:
            header += f" ({ex.start_date} – {ex.end_date})"
        if ex.location:
            header += f" | {ex.location}"
        story.append(_p(header, body))
        for b in ex.bullets:
            story.append(Paragraph(f"• {b}", bullet_style))
        story.append(Spacer(1, 0.06 * inch))

    story.append(_p("Education", heading))
    for edu in cv.education:
        if isinstance(edu, dict):
            inst = edu.get("institution", "")
            deg = edu.get("degree", "")
            field = edu.get("field", "")
            yrs = ""
            sy, ey = edu.get("start_year"), edu.get("end_year")
            if sy or ey:
                yrs = f"{sy or ''} – {ey or ''}"
            line = f"<b>{inst}</b>"
            if deg or field:
                line += f", {deg} {field}".strip()
            if yrs:
                line += f" ({yrs})"
            story.append(_p(line, body))
            if edu.get("details"):
                story.append(_p(str(edu["details"]), body))
        story.append(Spacer(1, 0.04 * inch))

    if cv.certifications:
        story.append(_p("Certifications", heading))
        for c in cv.certifications:
            if isinstance(c, dict):
                t = c.get("name", "")
                if c.get("issuer"):
                    t += f", {c['issuer']}"
                if c.get("year"):
                    t += f" ({c['year']})"
                story.append(_p(t, body))

    doc.build(story)
    return buffer.getvalue()


def cv_to_markdown(cv: GeneratedCV) -> str:
    lines: list[str] = []
    c = cv.contact or {}
    lines.append(f"# {c.get('name', 'Candidate')}")
    meta = [c.get("email"), c.get("phone"), c.get("location")]
    meta = [m for m in meta if m]
    if c.get("linkedin"):
        meta.append(c["linkedin"])
    if c.get("website"):
        meta.append(c["website"])
    lines.append(" | ".join(meta))
    lines.append("")
    lines.append("## Summary")
    lines.append(cv.professional_summary)
    lines.append("")
    lines.append("## Skills")
    lines.append(", ".join(cv.skills_highlighted))
    lines.append("")
    lines.append("## Experience")
    for ex in cv.experience:
        lines.append(f"### {ex.title} — {ex.company}")
        if ex.start_date or ex.end_date:
            lines.append(f"*{ex.start_date} – {ex.end_date}*" + (f" · {ex.location}" if ex.location else ""))
        for b in ex.bullets:
            lines.append(f"- {b}")
        lines.append("")
    lines.append("## Education")
    for edu in cv.education:
        if isinstance(edu, dict):
            bits = [edu.get("institution"), edu.get("degree"), edu.get("field")]
            lines.append("- " + " — ".join(x for x in bits if x))
    if cv.certifications:
        lines.append("")
        lines.append("## Certifications")
        for cert in cv.certifications:
            if isinstance(cert, dict):
                lines.append(f"- {cert.get('name', '')}")
    return "\n".join(lines)
