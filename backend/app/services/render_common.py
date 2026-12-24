"""Small helpers shared by the PDF and DOCX renderers."""

from __future__ import annotations

from xml.sax.saxutils import escape


def esc(value: str) -> str:
    return escape(str(value or ""))


def date_range(start: str, end: str) -> str:
    start = (start or "").strip()
    end = (end or "").strip()
    if start and end:
        return f"{start} – {end}"
    return start or end


def section_pairs(document: dict) -> list[tuple[str, object]]:
    """Ordered sections with only the ones that have content."""
    pairs: list[tuple[str, object]] = []
    if (document.get("summary") or "").strip():
        pairs.append(("Summary", document["summary"].strip()))
    skills = [s for s in document.get("skills") or [] if str(s).strip()]
    if skills:
        pairs.append(("Skills", skills))
    experience = [e for e in document.get("experience") or [] if (e.get("title") or e.get("org"))]
    if experience:
        pairs.append(("Experience", experience))
    projects = [p for p in document.get("projects") or [] if (p.get("name") or p.get("bullets"))]
    if projects:
        pairs.append(("Projects", projects))
    education = [e for e in document.get("education") or [] if (e.get("degree") or e.get("org"))]
    if education:
        pairs.append(("Education", education))
    certifications = [c for c in document.get("certifications") or [] if (c.get("title") or c.get("issuer"))]
    if certifications:
        pairs.append(("Certifications", certifications))
    languages = [l for l in document.get("languages") or [] if str(l).strip()]
    if languages:
        pairs.append(("Languages", languages))
    return pairs
