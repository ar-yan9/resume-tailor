"""Job description parsing: must-have vs nice-to-have, plus keyword weights."""

from __future__ import annotations

import re

from .skills import find_skills

MUST_HEADINGS = (
    "must have",
    "must-have",
    "requirements",
    "required",
    "required skills",
    "qualifications",
    "basic qualifications",
    "minimum qualifications",
    "what you'll need",
    "what you need",
    "who you are",
    "essential",
    "skills required",
)

NICE_HEADINGS = (
    "nice to have",
    "nice-to-have",
    "preferred",
    "preferred qualifications",
    "bonus",
    "bonus points",
    "good to have",
    "plus",
    "desirable",
    "added advantage",
)

RESPONSIBILITY_HEADINGS = (
    "responsibilities",
    "what you'll do",
    "what you will do",
    "the role",
    "about the role",
    "job description",
    "day to day",
)

WEIGHTS = {"must": 1.0, "nice": 0.35, "neutral": 0.6}

COMPANY_PATTERNS = (
    re.compile(r"^\s*company\s*[:\-]\s*(.+)$", re.IGNORECASE),
    re.compile(r"\bat\s+([A-Z][A-Za-z0-9&.\- ]{1,40}?)(?:[,.\n]|$)"),
)
ROLE_PATTERNS = (
    re.compile(r"^\s*(?:job\s*title|role|position)\s*[:\-]\s*(.+)$", re.IGNORECASE),
    re.compile(r"^\s*(?:hiring|looking for)\s+(?:an?\s+)?(.+)$", re.IGNORECASE),
)


def _clean_heading(line: str) -> str:
    return re.sub(r"[^a-z0-9 /&'\-]", "", line.strip().lower()).strip()


def _section_of(line: str) -> str | None:
    """Return 'must', 'nice', 'resp' or None if the line is not a heading."""
    if not line or len(line) > 70:
        return None
    cleaned = _clean_heading(line)
    if not cleaned:
        return None
    for heading in MUST_HEADINGS:
        if cleaned == heading or cleaned.startswith(heading + " "):
            return "must"
    for heading in NICE_HEADINGS:
        if cleaned == heading or cleaned.startswith(heading + " "):
            return "nice"
    for heading in RESPONSIBILITY_HEADINGS:
        if cleaned == heading or cleaned.startswith(heading + " "):
            return "resp"
    return None


def _guess_company(text: str) -> str:
    for line in text.splitlines()[:12]:
        for pattern in COMPANY_PATTERNS[:1]:
            match = pattern.match(line)
            if match:
                return match.group(1).strip()[:80]
    match = COMPANY_PATTERNS[1].search(text[:600])
    if match:
        candidate = match.group(1).strip()
        if candidate.lower() not in {"the", "a", "an", "our", "this"}:
            return candidate[:80]
    return ""


def _guess_role(text: str) -> str:
    for line in text.splitlines()[:12]:
        for pattern in ROLE_PATTERNS:
            match = pattern.match(line)
            if match:
                return match.group(1).strip(" .:-")[:100]
    for line in text.splitlines()[:6]:
        stripped = line.strip()
        if 3 <= len(stripped) <= 80 and not stripped.endswith("."):
            if any(word in stripped.lower() for word in ("engineer", "developer", "analyst", "intern", "designer", "manager", "scientist")):
                return stripped
    return ""


def parse_jd(text: str) -> dict:
    """Parse a job description into weighted keyword buckets."""
    text = text or ""
    section = "neutral"
    weights: dict[str, float] = {}
    mentions: dict[str, int] = {}
    must_lines: list[str] = []
    nice_lines: list[str] = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        heading = _section_of(line)
        if heading:
            section = "neutral" if heading == "resp" else heading
            continue
        found = find_skills(line)
        for skill, count in found.items():
            weight = WEIGHTS[section]
            weights[skill] = max(weights.get(skill, 0.0), weight)
            mentions[skill] = mentions.get(skill, 0) + count
        if section == "must" and found:
            must_lines.append(line[:200])
        if section == "nice" and found:
            nice_lines.append(line[:200])

    must_have = sorted(
        ({"skill": s, "weight": round(w, 2), "mentions": mentions[s]}
         for s, w in weights.items() if w == WEIGHTS["must"]),
        key=lambda item: (-item["mentions"], item["skill"]),
    )
    nice_to_have = sorted(
        ({"skill": s, "weight": round(w, 2), "mentions": mentions[s]}
         for s, w in weights.items() if w == WEIGHTS["nice"]),
        key=lambda item: (-item["mentions"], item["skill"]),
    )
    other = sorted(
        ({"skill": s, "weight": round(w, 2), "mentions": mentions[s]}
         for s, w in weights.items() if w == WEIGHTS["neutral"]),
        key=lambda item: (-item["mentions"], item["skill"]),
    )

    notes: list[str] = []
    if not must_have and not nice_to_have and other:
        notes.append(
            "No requirement headings were found, so every keyword is weighted equally."
        )
    if not weights:
        notes.append(
            "No known skills were found in this description. Add the skills it asks for manually."
        )

    years = sorted({int(n) for n in re.findall(r"(\d{1,2})\+?\s*(?:years|yrs)", text, re.IGNORECASE)})

    return {
        "role_title": _guess_role(text),
        "company": _guess_company(text),
        "must_have": must_have,
        "nice_to_have": nice_to_have,
        "other": other,
        "years_experience": years[0] if years else None,
        "notes": notes,
    }


def keyword_weight_map(analysis: dict) -> dict[str, float]:
    """Flat keyword -> weight map used by the rubric."""
    weights: dict[str, float] = {}
    for bucket in ("must_have", "nice_to_have", "other"):
        for item in analysis.get(bucket, []) or []:
            skill = item.get("skill", "")
            if skill:
                weights[skill] = max(weights.get(skill, 0.0), float(item.get("weight", 0.5)))
    return weights
