"""Assemble a resume document from confirmed profile data and one job."""

from __future__ import annotations

from .jd_parse import keyword_weight_map
from .skills import canonicalise, find_skills

ALL_SECTIONS = [
    "summary",
    "skills",
    "experience",
    "projects",
    "education",
    "certifications",
    "languages",
]


def _entry_text(entry: dict) -> str:
    parts = [str(entry.get(key, "")) for key in ("title", "org", "name", "location")]
    parts.extend(str(b) for b in entry.get("bullets") or [])
    parts.extend(str(s) for s in entry.get("stack") or [])
    return " ".join(parts)


def _match_count(entry: dict, weights: dict[str, float]) -> float:
    found = find_skills(_entry_text(entry))
    return sum(weights.get(skill, 0.0) for skill in found)


def build_document(
    profile: dict,
    analysis: dict | None = None,
    include: list[str] | None = None,
    summary_override: str | None = None,
) -> dict:
    analysis = analysis or {}
    weights = keyword_weight_map(analysis)
    include = include or ALL_SECTIONS

    contact = dict(profile.get("contact") or {})
    contact["links"] = [dict(link) for link in (contact.get("links") or [])]

    skills = [str(s) for s in profile.get("skills") or [] if str(s).strip()]
    # Job-matched skills first, the rest after, with the original order kept
    # inside each group so the resume reads naturally.
    skills.sort(key=lambda skill: -weights.get(canonicalise(skill), 0.0))

    summary = (summary_override or "").strip() or (profile.get("summary") or "").strip()
    if not summary:
        headline = (contact.get("headline") or "").strip()
        top = skills[:4]
        if headline and top:
            summary = f"{headline}. Hands-on with {', '.join(top)}."
        elif top:
            summary = f"Hands-on with {', '.join(top)}."
        else:
            summary = headline

    projects = [dict(p) for p in profile.get("projects") or []]
    if weights:
        projects.sort(key=lambda entry: -_match_count(entry, weights))

    document = {
        "contact": contact,
        "summary": summary,
        "skills": skills,
        "experience": [dict(e) for e in profile.get("experience") or []],
        "projects": projects,
        "education": [dict(e) for e in profile.get("education") or []],
        "certifications": [dict(c) for c in profile.get("certifications") or []],
        "languages": [str(l) for l in profile.get("languages") or []],
    }

    for section in ALL_SECTIONS:
        if section not in include:
            document[section] = [] if section != "summary" else ""
    return document
