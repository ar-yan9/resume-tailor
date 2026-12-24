"""Local OCR for certificate images.

Tesseract runs on this machine: no paid service, no network, nothing leaves the
server. If the binary or the python wrapper is missing, or the picture has no
readable text, the caller gets a plain message and the manual form, never a
guessed field.
"""

from __future__ import annotations

import io
import re

from .text_extract import ExtractionError, normalise_text


def ocr_available() -> bool:
    try:
        import pytesseract  # noqa: F401
        from PIL import Image  # noqa: F401
    except ImportError:
        return False
    try:
        import pytesseract

        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def _load_image(data: bytes):
    from PIL import Image

    try:
        image = Image.open(io.BytesIO(data))
    except Exception as exc:
        raise ExtractionError("That file could not be opened as an image") from exc
    image = image.convert("L")
    # Small screenshots read badly; scale up before handing them to tesseract.
    width, height = image.size
    if width < 1400:
        factor = min(3.0, 1400 / max(width, 1))
        image = image.resize((int(width * factor), int(height * factor)))
    return image


def image_text(data: bytes) -> str:
    if not ocr_available():
        raise ExtractionError(
            "Image reading is not available on this server (OCR is not installed). "
            "Type the title, issuer, date and credential ID, or upload the PDF version."
        )
    import pytesseract

    image = _load_image(data)
    best = ""
    for config in ("--psm 3", "--psm 6"):
        try:
            text = pytesseract.image_to_string(image, config=config)
        except Exception as exc:  # tesseract missing at runtime, bad image, ...
            raise ExtractionError(
                "The image could not be read. Type the certificate fields instead."
            ) from exc
        text = normalise_text(text)
        if len(text) > len(best):
            best = text
        if len(best) >= 40:
            break

    letters = len(re.findall(r"[A-Za-z]", best))
    if letters < 15:
        raise ExtractionError(
            "No readable text was found in this image. It may be blurry or a photo at an angle. "
            "Type the title, issuer, date and credential ID instead."
        )
    return best
