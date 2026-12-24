"""Keyword stuffing detection.

Real parsers and recruiters both punish a resume that repeats the job
description. This checks density and repetition, and says what to cut.
"""

from __future__ import annotations

import re
from collections import Counter

MAX_SKILL_ITEMS = 35
MAX_KEYWORD_MENTIONS = 8
MAX_DENSITY = 0.09


def document_text(document: dict) -> str:
    parts: list[str] = []
    contact = document.get("contact") or {}
    parts.extend(str(contact.get(key, "")) for key in ("name", "headline", "email", "phone", "location"))
    parts.append(str(document.get("summary") or ""))
    parts.extend(str(skill) for skill in document.get("skills") or [])
    for section in ("experience", "projects"):
        for entry in document.get(section) or []:
            parts.extend(str(entry.get(key, "")) for key in ("title", "org", "name", "location", "start", "end"))
            parts.extend(str(b) for b in entry.get("bullets") or [])
            parts.extend(str(s) for s in entry.get("stack") or [])
    for entry in document.get("education") or []:
        parts.extend(str(entry.get(key, "")) for key in ("degree", "org", "details"))
    for entry in document.get("certifications") or []:
        parts.extend(str(entry.get(key, "")) for key in ("title", "issuer", "credential_id"))
    parts.extend(str(lang) for lang in document.get("languages") or [])
    return "\n".join(part for part in parts if part)


def prose_text(document: dict) -> str:
    """The writing, without the skills list or contact block. Density is
    measured here: a skills list is a list, not prose."""
    parts: list[str] = [str(document.get("summary") or "")]
    for section in ("experience", "projects"):
        for entry in document.get(section) or []:
            parts.extend(str(b) for b in entry.get("bullets") or [])
    for entry in document.get("education") or []:
        parts.append(str(entry.get("details") or ""))
    return "\n".join(part for part in parts if part)


def word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9+#.\-]*", text))


def analyse(document: dict, keyword_weights: dict[str, float] | None = None) -> dict:
    text = document_text(document)
    prose = prose_text(document)
    prose_words = max(word_count(prose), 1)
    flags: list[str] = []
    penalty = 0.0

    for keyword, weight in (keyword_weights or {}).items():
        if not keyword:
            continue
        count = len(re.findall(rf"(?<![A-Za-z0-9]){re.escape(keyword)}(?![A-Za-z0-9+#])", text, re.IGNORECASE))
        if count > MAX_KEYWORD_MENTIONS:
            flags.append(
                f"'{keyword}' appears {count} times. Keep it to a handful of real mentions."
            )
            penalty += 1.5

    total_keyword_mentions = 0
    for keyword in (keyword_weights or {}):
        total_keyword_mentions += len(
            re.findall(rf"(?<![A-Za-z0-9]){re.escape(keyword)}(?![A-Za-z0-9+#])", prose, re.IGNORECASE)
        )
    density = total_keyword_mentions / prose_words
    if density > MAX_DENSITY:
        flags.append(
            f"About {density * 100:.0f}% of the words are job keywords. Normal writing is under "
            f"{MAX_DENSITY * 100:.0f}%."
        )
        penalty += 3.0

    skills = [s for s in document.get("skills") or [] if str(s).strip()]
    if len(skills) > MAX_SKILL_ITEMS:
        flags.append(f"The skills section lists {len(skills)} items. Trim it to the ones you can defend.")
        penalty += 1.5

    duplicates = [text_ for text_, count in Counter(
        str(b).strip().lower()
        for section in ("experience", "projects")
        for entry in document.get(section) or []
        for b in entry.get("bullets") or []
        if str(b).strip()
    ).items() if count > 1]
    if duplicates:
        flags.append(f"{len(duplicates)} bullet point(s) are repeated word for word.")
        penalty += 1.0

    return {
        "flags": flags,
        "penalty": min(penalty, 10.0),
        "density": round(density, 4),
        "keyword_mentions": total_keyword_mentions,
        "skill_count": len(skills),
        "words": word_count(text),
    }
