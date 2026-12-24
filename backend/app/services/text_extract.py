"""Text extraction from PDF, DOCX and plain text files."""

from __future__ import annotations

import io
import re
import zipfile
from xml.etree import ElementTree

WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class ExtractionError(Exception):
    """Raised with a message that is safe to show the user."""


def normalise_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _pdf_text(data: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover - dependency is declared
        raise ExtractionError("PDF support is not installed on the server") from exc

    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception as exc:
        raise ExtractionError("That file could not be opened as a PDF") from exc

    if reader.is_encrypted:
        try:
            if reader.decrypt("") == 0:
                raise ExtractionError(
                    "This PDF is password protected. Remove the password and try again."
                )
        except ExtractionError:
            raise
        except Exception as exc:
            raise ExtractionError(
                "This PDF is password protected. Remove the password and try again."
            ) from exc

    pages: list[str] = []
    for page in reader.pages:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            pages.append("")
    text = normalise_text("\n".join(pages))
    if len(text) < 40:
        raise ExtractionError(
            "No text found in this PDF. It looks like a scan or an image export, so there is "
            "nothing to read. Paste the details instead."
        )
    return text


def _docx_text(data: bytes) -> str:
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise ExtractionError("That file could not be opened as a .docx document") from exc

    names = archive.namelist()
    if "word/document.xml" not in names:
        raise ExtractionError("That .docx file has no readable document body")

    def paragraphs(xml_bytes: bytes) -> list[str]:
        try:
            root = ElementTree.fromstring(xml_bytes)
        except ElementTree.ParseError:
            return []
        out: list[str] = []
        for para in root.iter(f"{WORD_NS}p"):
            pieces: list[str] = []
            for node in para.iter():
                if node.tag == f"{WORD_NS}t" and node.text:
                    pieces.append(node.text)
                elif node.tag == f"{WORD_NS}tab":
                    pieces.append("\t")
                elif node.tag in {f"{WORD_NS}br", f"{WORD_NS}cr"}:
                    pieces.append("\n")
            line = "".join(pieces).strip()
            if line:
                out.append(line)
        return out

    lines = paragraphs(archive.read("word/document.xml"))
    # Headers and footers often hold the contact block.
    for extra in sorted(n for n in names if re.match(r"word/(header|footer)\d*\.xml$", n)):
        lines.extend(paragraphs(archive.read(extra)))
    text = normalise_text("\n".join(lines))
    if len(text) < 20:
        raise ExtractionError("That .docx file has almost no text in it")
    return text


def _plain_text(data: bytes) -> str:
    for encoding in ("utf-8", "cp1252", "latin-1"):
        try:
            return normalise_text(data.decode(encoding))
        except UnicodeDecodeError:
            continue
    raise ExtractionError("That text file is not in a readable encoding")


def extract_text(filename: str, data: bytes) -> str:
    name = (filename or "").lower()
    if not data:
        raise ExtractionError("The uploaded file is empty")
    if name.endswith(".pdf") or data[:4] == b"%PDF":
        return _pdf_text(data)
    if name.endswith(".docx"):
        return _docx_text(data)
    if name.endswith(".doc"):
        raise ExtractionError(
            "Old .doc files are not supported. Save it as .docx or PDF and try again."
        )
    if name.endswith((".txt", ".md")):
        return _plain_text(data)
    raise ExtractionError("Upload a PDF, DOCX or TXT file")
