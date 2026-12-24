"""Extraction is tested against real files, built in the test."""

import io

import pytest
from docx import Document as DocxDocument
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.services.text_extract import ExtractionError, extract_text


def make_pdf(lines: list[str]) -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    y = 780
    for line in lines:
        pdf.drawString(60, y, line)
        y -= 16
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def make_blank_pdf() -> bytes:
    """A PDF with no text layer, like a scan."""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.rect(60, 60, 400, 600, stroke=1, fill=0)
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def make_docx(paragraphs: list[str], header: str | None = None) -> bytes:
    doc = DocxDocument()
    for text in paragraphs:
        doc.add_paragraph(text)
    if header:
        doc.sections[0].header.paragraphs[0].text = header
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def test_pdf_text_is_read():
    text = extract_text("resume.pdf", make_pdf(["Aryan Kumar", "aryan@example.com", "Python developer"]))
    assert "Aryan Kumar" in text
    assert "aryan@example.com" in text


def test_scanned_pdf_gets_a_clear_message():
    with pytest.raises(ExtractionError) as excinfo:
        extract_text("scan.pdf", make_blank_pdf())
    assert "scan" in str(excinfo.value).lower() or "image" in str(excinfo.value).lower()


def test_docx_body_and_header_are_read():
    data = make_docx(["Experience", "Built APIs in Python"], header="Aryan Kumar | aryan@example.com")
    text = extract_text("resume.docx", data)
    assert "Built APIs in Python" in text
    assert "aryan@example.com" in text


def test_plain_text_utf8_and_cp1252():
    assert "Résumé" in extract_text("a.txt", "Résumé".encode("utf-8"))
    assert "Résumé" in extract_text("b.txt", "Résumé".encode("cp1252"))


def test_unsupported_and_broken_files():
    with pytest.raises(ExtractionError):
        extract_text("photo.png", b"\x89PNG\r\n\x1a\n")
    with pytest.raises(ExtractionError):
        extract_text("broken.pdf", b"%PDF-1.4 not really a pdf")
    with pytest.raises(ExtractionError):
        extract_text("empty.pdf", b"")
