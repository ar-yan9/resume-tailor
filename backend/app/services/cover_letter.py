"""A cover letter built only from confirmed profile facts."""

from __future__ import annotations

from datetime import date

from .jd_parse import keyword_weight_map
from .skills import canonicalise, find_skills


def _first_evidence(profile: dict, weights: dict[str, float]) -> str:
    """Pick the project or role with the most job keywords, and describe it
    with the user's own bullet."""
    candidates: list[tuple[float, str]] = []
    for entry in profile.get("projects") or []:
        text = " ".join(
            [entry.get("name", ""), " ".join(entry.get("stack") or [])] + list(entry.get("bullets") or [])
        )
        found = find_skills(text)
        score = sum(weights.get(skill, 0.0) for skill in found)
        if entry.get("name"):
            candidates.append((score, entry["name"]))
    for entry in profile.get("experience") or []:
        text = " ".join([entry.get("title", ""), entry.get("org", "")] + list(entry.get("bullets") or []))
        found = find_skills(text)
        score = sum(weights.get(skill, 0.0) for skill in found) + 0.01
        if entry.get("title"):
            candidates.append((score, entry["title"]))
    if not candidates:
        return ""
    candidates.sort(reverse=True)
    return candidates[0][1]


def build_cover_letter(
    profile: dict,
    analysis: dict | None = None,
    company: str = "",
    role_title: str = "",
) -> str:
    analysis = analysis or {}
    weights = keyword_weight_map(analysis)
    contact = profile.get("contact") or {}
    name = contact.get("name") or "Your name"
    email = contact.get("email", "")
    phone = contact.get("phone", "")
    location = contact.get("location", "")

    company = (company or analysis.get("company") or "").strip()
    role = (role_title or analysis.get("role_title") or "").strip() or "the role"

    skills = [canonicalise(str(s)) for s in profile.get("skills") or [] if str(s).strip()]
    matched = [skill for skill in skills if skill in weights]
    matched.sort(key=lambda skill: -weights.get(skill, 0.0))
    top_skills = matched[:3] or skills[:3]

    evidence = _first_evidence(profile, weights)
    summary = (profile.get("summary") or "").strip()

    lines: list[str] = []
    header = " | ".join(bit for bit in (email, phone, location) if bit)
    lines.append(name)
    if header:
        lines.append(header)
    lines.append("")
    lines.append(date.today().strftime("%d %B %Y"))
    lines.append("")
    lines.append("Dear Hiring Manager,")
    lines.append("")
    opening = f"I am writing to apply for {role}"
    if company:
        opening += f" at {company}"
    opening += "."
    if summary:
        opening += f" {summary}"
    lines.append(opening)

    if top_skills:
        lines.append("")
        lines.append(
            "The work I have done so far lines up with what the role asks for: I have used "
            + ", ".join(top_skills[:-1])
            + (f" and {top_skills[-1]}" if len(top_skills) > 1 else top_skills[0])
            + " in real projects, and everything on my resume is something I can walk you through."
        )
    if evidence:
        lines.append("")
        lines.append(
            f"A recent example is {evidence}. My resume lists what I built there and the result, "
            "with the numbers I can defend."
        )

    lines.append("")
    lines.append(
        "I would welcome the chance to talk about the role and where I can contribute first. "
        "Thank you for your time."
    )
    lines.append("")
    lines.append("Sincerely,")
    lines.append(name)
    return "\n".join(lines).strip() + "\n"


def export_filename(name: str, company: str, extension: str) -> str:
    safe_name = "".join(ch for ch in (name or "Aryan").split()[-1:][0] if ch.isalnum()) or "Resume"
    safe_company = "".join(ch for ch in (company or "").title() if ch.isalnum()) or "Company"
    return f"{safe_name}_Resume_{safe_company}.{extension}"
