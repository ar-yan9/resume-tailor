"""Render a resume document to an ATS-safe single-column PDF."""

from __future__ import annotations

import io

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import (
    HRFlowable,
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

from .render_common import date_range, esc, section_pairs


def _styles(template: str) -> dict[str, ParagraphStyle]:
    if template == "compact":
        base_size, heading_size, name_size = 9.0, 9.5, 16.0
    elif template == "modern":
        base_size, heading_size, name_size = 10.0, 10.5, 19.0
    else:
        base_size, heading_size, name_size = 10.0, 10.5, 20.0

    return {
        "name": ParagraphStyle(
            "name", fontName="Helvetica-Bold", fontSize=name_size, leading=name_size + 2, spaceAfter=2
        ),
        "headline": ParagraphStyle(
            "headline", fontName="Helvetica", fontSize=base_size + 0.5, leading=base_size + 3,
            textColor=colors.HexColor("#333333"),
        ),
        "contact": ParagraphStyle(
            "contact", fontName="Helvetica", fontSize=base_size - 0.5, leading=base_size + 2,
            textColor=colors.HexColor("#444444"), spaceBefore=3,
        ),
        "section": ParagraphStyle(
            "section", fontName="Helvetica-Bold", fontSize=heading_size, leading=heading_size + 3,
            spaceBefore=9, spaceAfter=3,
        ),
        "body": ParagraphStyle("body", fontName="Helvetica", fontSize=base_size, leading=base_size + 3.5),
        "role": ParagraphStyle(
            "role", fontName="Helvetica-Bold", fontSize=base_size, leading=base_size + 3.5
        ),
        "meta": ParagraphStyle(
            "meta", fontName="Helvetica-Oblique", fontSize=base_size - 0.5, leading=base_size + 2,
            textColor=colors.HexColor("#444444"),
        ),
    }


def _bullets(items: list[str], style: ParagraphStyle) -> ListFlowable:
    return ListFlowable(
        [ListItem(Paragraph(esc(item), style), leftIndent=10) for item in items],
        bulletType="bullet",
        bulletFontName="Helvetica",
        bulletFontSize=style.fontSize,
        leftIndent=10,
        bulletOffsetY=0,
        start="•",
    )


def render_pdf(document: dict, template: str = "classic") -> bytes:
    styles = _styles(template)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"{document.get('contact', {}).get('name', 'Resume')} - Resume",
        author=document.get("contact", {}).get("name", ""),
    )
    story: list = []
    contact = document.get("contact") or {}

    if contact.get("name"):
        story.append(Paragraph(esc(contact["name"]), styles["name"]))
    if contact.get("headline"):
        story.append(Paragraph(esc(contact["headline"]), styles["headline"]))
    contact_bits = [
        contact.get("email", ""),
        contact.get("phone", ""),
        contact.get("location", ""),
    ]
    contact_bits += [link.get("url", "") for link in contact.get("links") or [] if link.get("url")]
    contact_line = "  |  ".join(bit for bit in contact_bits if bit)
    if contact_line:
        story.append(Paragraph(esc(contact_line), styles["contact"]))

    for heading, body in section_pairs(document):
        story.append(Paragraph(esc(heading.upper()), styles["section"]))
        story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#999999"), spaceAfter=4))
        if heading == "Summary":
            story.append(Paragraph(esc(body), styles["body"]))
        elif heading == "Skills":
            story.append(Paragraph(esc(", ".join(body)), styles["body"]))
        elif heading in {"Experience", "Projects"}:
            for entry in body:
                title = entry.get("title") or entry.get("name") or ""
                org = entry.get("org") or ""
                line = " — ".join(bit for bit in (title, org) if bit)
                story.append(Paragraph(esc(line), styles["role"]))
                meta = " | ".join(
                    bit for bit in (
                        entry.get("location", ""),
                        date_range(entry.get("start", ""), entry.get("end", "")),
                        ", ".join(entry.get("stack") or []),
                        entry.get("link", ""),
                    ) if bit
                )
                if meta:
                    story.append(Paragraph(esc(meta), styles["meta"]))
                if entry.get("bullets"):
                    story.append(_bullets(entry["bullets"], styles["body"]))
                story.append(Spacer(1, 4))
        elif heading == "Education":
            for entry in body:
                line = " — ".join(bit for bit in (entry.get("degree", ""), entry.get("org", "")) if bit)
                story.append(Paragraph(esc(line), styles["role"]))
                meta = date_range(entry.get("start", ""), entry.get("end", ""))
                if meta:
                    story.append(Paragraph(esc(meta), styles["meta"]))
                if entry.get("details"):
                    story.append(Paragraph(esc(entry["details"]), styles["body"]))
                story.append(Spacer(1, 3))
        elif heading == "Certifications":
            for entry in body:
                line = " — ".join(
                    bit for bit in (entry.get("title", ""), entry.get("issuer", ""), entry.get("date", "")) if bit
                )
                if entry.get("credential_id"):
                    line += f" (ID: {entry['credential_id']})"
                story.append(Paragraph(esc(line), styles["body"]))
                if entry.get("url"):
                    story.append(Paragraph(esc(entry["url"]), styles["meta"]))
        elif heading == "Languages":
            story.append(Paragraph(esc(", ".join(body)), styles["body"]))

    doc.build(story)
    return buffer.getvalue()
