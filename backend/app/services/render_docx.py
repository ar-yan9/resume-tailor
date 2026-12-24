"""Render a resume document to a single-column DOCX."""

from __future__ import annotations

import io

from docx import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor

from .render_common import date_range, section_pairs


def render_docx(document: dict, template: str = "classic") -> bytes:
    doc = DocxDocument()
    base = 10.5 if template == "compact" else 11.0

    section = doc.sections[0]
    section.left_margin = Cm(1.7)
    section.right_margin = Cm(1.7)
    section.top_margin = Cm(1.4)
    section.bottom_margin = Cm(1.4)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(base)

    contact = document.get("contact") or {}
    if contact.get("name"):
        para = doc.add_paragraph()
        run = para.add_run(contact["name"])
        run.bold = True
        run.font.size = Pt(20 if template != "compact" else 17)
        para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    if contact.get("headline"):
        para = doc.add_paragraph()
        run = para.add_run(contact["headline"])
        run.font.size = Pt(base + 0.5)
        run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    bits = [contact.get("email", ""), contact.get("phone", ""), contact.get("location", "")]
    bits += [link.get("url", "") for link in contact.get("links") or [] if link.get("url")]
    line = " | ".join(bit for bit in bits if bit)
    if line:
        para = doc.add_paragraph()
        run = para.add_run(line)
        run.font.size = Pt(base - 0.5)
        run.font.color.rgb = RGBColor(0x44, 0x44, 0x44)

    for heading, body in section_pairs(document):
        para = doc.add_paragraph()
        para.paragraph_format.space_before = Pt(10)
        para.paragraph_format.space_after = Pt(3)
        run = para.add_run(heading.upper())
        run.bold = True
        run.font.size = Pt(base + 0.5)

        if heading == "Summary":
            doc.add_paragraph(body)
        elif heading == "Skills":
            doc.add_paragraph(", ".join(body))
        elif heading in {"Experience", "Projects"}:
            for entry in body:
                title = entry.get("title") or entry.get("name") or ""
                org = entry.get("org") or ""
                para = doc.add_paragraph()
                run = para.add_run(" — ".join(bit for bit in (title, org) if bit))
                run.bold = True
                meta_bits = [
                    entry.get("location", ""),
                    date_range(entry.get("start", ""), entry.get("end", "")),
                    ", ".join(entry.get("stack") or []),
                    entry.get("link", ""),
                ]
                meta = " | ".join(bit for bit in meta_bits if bit)
                if meta:
                    meta_para = doc.add_paragraph()
                    meta_run = meta_para.add_run(meta)
                    meta_run.italic = True
                    meta_run.font.size = Pt(base - 0.5)
                for bullet in entry.get("bullets") or []:
                    doc.add_paragraph(bullet, style="List Bullet")
        elif heading == "Education":
            for entry in body:
                para = doc.add_paragraph()
                run = para.add_run(
                    " — ".join(bit for bit in (entry.get("degree", ""), entry.get("org", "")) if bit)
                )
                run.bold = True
                meta = date_range(entry.get("start", ""), entry.get("end", ""))
                if meta:
                    meta_para = doc.add_paragraph()
                    meta_run = meta_para.add_run(meta)
                    meta_run.italic = True
                    meta_run.font.size = Pt(base - 0.5)
                if entry.get("details"):
                    doc.add_paragraph(entry["details"])
        elif heading == "Certifications":
            for entry in body:
                line = " — ".join(
                    bit for bit in (entry.get("title", ""), entry.get("issuer", ""), entry.get("date", "")) if bit
                )
                if entry.get("credential_id"):
                    line += f" (ID: {entry['credential_id']})"
                doc.add_paragraph(line)
                if entry.get("url"):
                    doc.add_paragraph(entry["url"])
        elif heading == "Languages":
            doc.add_paragraph(", ".join(body))

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
