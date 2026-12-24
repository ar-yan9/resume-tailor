"""The image path: real OCR on a generated image, plus the honest fallbacks."""

from __future__ import annotations

import io

import pytest
from PIL import Image, ImageDraw, ImageFont

from app.services import ocr as ocr_module

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def make_certificate_image(lines: list[str]) -> bytes:
    image = Image.new("RGB", (1240, 700), "white")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype(FONT_PATH, 34)
    except OSError:  # pragma: no cover - font always present on CI images
        font = ImageFont.load_default()
    y = 60
    for line in lines:
        draw.text((70, y), line, fill="black", font=font)
        y += 62
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


CERT_LINES = [
    "Coursera",
    "Certificate of Completion",
    "Google IT Automation with Python",
    "Issued: 12 March 2026",
    "Credential ID: 8FJ2K9QW7L",
    "Verify at https://coursera.org/verify/8FJ2K9QW7L",
]


@pytest.mark.skipif(not ocr_module.ocr_available(), reason="tesseract is not installed here")
def test_image_certificate_is_read_with_ocr(user_client):
    data = make_certificate_image(CERT_LINES)
    response = user_client.post(
        "/api/import/certificate", files={"file": ("cert.png", data, "image/png")}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["issuer"] == "Coursera"
    assert "Google IT Automation" in body["title"]
    assert body["credential_id"] == "8FJ2K9QW7L"
    assert body["confidence"] in {"medium", "low"}
    assert any("OCR" in warning for warning in body["warnings"])


@pytest.mark.skipif(not ocr_module.ocr_available(), reason="tesseract is not installed here")
def test_blank_image_returns_no_fields_and_a_reason(user_client):
    blank = Image.new("RGB", (900, 500), "white")
    buffer = io.BytesIO()
    blank.save(buffer, format="PNG")
    response = user_client.post(
        "/api/import/certificate", files={"file": ("blank.png", buffer.getvalue(), "image/png")}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == ""
    assert body["issuer"] == ""
    assert body["confidence"] == "low"
    assert body["warnings"]


def test_without_ocr_the_app_asks_for_the_fields(user_client, monkeypatch):
    monkeypatch.setattr(ocr_module, "ocr_available", lambda: False)
    data = make_certificate_image(CERT_LINES)
    response = user_client.post(
        "/api/import/certificate", files={"file": ("cert.png", data, "image/png")}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == ""
    assert "OCR is not installed" in body["warnings"][0]


def test_corrupt_image_is_reported_not_guessed(user_client):
    response = user_client.post(
        "/api/import/certificate", files={"file": ("x.png", b"not an image at all", "image/png")}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == ""
    assert body["warnings"]
