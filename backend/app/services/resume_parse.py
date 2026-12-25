"""Parse an existing resume into a profile draft.

Everything here is a guess made from the text layout. The result is never saved
automatically: the app shows it as a draft, the user edits it, and only then
does it become part of their profile.
"""

from __future__ import annotations

import re

from .skills import canonicalise, find_skills

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"\+?\d[\d\s().\-]{8,18}\d")
URL_RE = re.compile(r"https?://[^\s,;)]+|(?:www\.)[^\s,;)]+")
MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
DATE_RANGE_RE = re.compile(
    rf"((?:{MONTH}\s*)?\d{{4}}|\d{{1,2}}/\d{{4}})\s*(?:–|—|-|to)\s*"
    rf"((?:present|current|now|ongoing)|(?:{MONTH}\s*)?\d{{4}}|\d{{1,2}}/\d{{4}})",
    re.IGNORECASE,
)
BULLET_RE = re.compile(r"^\s*(?:[•▪‣●○◦*\-–—]|\d{1,2}[.)])\s+")

SECTION_ALIASES = {
    "summary": ("summary", "profile", "objective", "about", "about me", "career objective"),
    "experience": (
        "experience",
        "work experience",
        "professional experience",
        "employment",
        "employment history",
        "internship",
        "internships",
        "work history",
    ),
    "education": ("education", "academics", "academic background", "qualifications"),
    "skills": ("skills", "technical skills", "core skills", "key skills", "technologies", "tech stack"),
    "projects": ("projects", "personal projects", "academic projects", "key projects"),
    "certifications": ("certifications", "certificates", "licenses", "courses", "training"),
    "achievements": ("achievements", "awards", "honors", "honours", "accomplishments"),
    "languages": ("languages", "languages known"),
    "publications": ("publications", "research", "papers"),
}

DEGREE_HINTS = (
    "b.tech", "btech", "b.e.", "bca", "mca", "b.sc", "m.sc", "bachelor", "master",
    "m.tech", "mtech", "b.com", "mba", "ph.d", "phd", "diploma", "intermediate", "class 12",
)


def _heading_key(line: str) -> str | None:
    cleaned = re.sub(r"[^a-z ]", "", line.strip().lower()).strip()
    if not cleaned or len(cleaned) > 40:
        return None
    for key, aliases in SECTION_ALIASES.items():
        if cleaned in aliases:
            return key
    return None


def _split_sections(lines: list[str]) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for line in lines:
        key = _heading_key(line)
        if key:
            current = key
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return sections


def _contact(text: str, header_lines: list[str]) -> dict:
    email = EMAIL_RE.search(text)
    phone_candidates = [m.group(0).strip() for m in PHONE_RE.finditer(text)]
    phone = ""
    for candidate in phone_candidates:
        digits = re.sub(r"\D", "", candidate)
        if 10 <= len(digits) <= 13:
            phone = re.sub(r"\s+", " ", candidate).strip()
            break
    links = []
    seen = set()
    for raw in URL_RE.findall(text):
        url = raw.rstrip(".,;)")
        if not url.lower().startswith("http"):
            url = "https://" + url
        key = url.lower().rstrip("/")
        if key in seen:
            continue
        seen.add(key)
        if "linkedin.com" in key:
            label = "LinkedIn"
        elif "github.com" in key:
            label = "GitHub"
        else:
            label = "Portfolio"
        links.append({"label": label, "url": url})

    name = ""
    for line in header_lines[:4]:
        stripped = line.strip()
        if not stripped or EMAIL_RE.search(stripped) or URL_RE.search(stripped):
            continue
        if re.search(r"\d", stripped):
            continue
        words = stripped.split()
        if 1 <= len(words) <= 4 and len(stripped) <= 48:
            name = stripped
            break

    headline = ""
    for line in header_lines[:6]:
        stripped = line.strip()
        if stripped and stripped != name and not EMAIL_RE.search(stripped) and not URL_RE.search(stripped):
            if 2 <= len(stripped.split()) <= 10:
                headline = stripped
                break

    location = ""
    for line in header_lines[:6]:
        match = re.search(r"\b(Bengaluru|Bangalore|Delhi|Mumbai|Pune|Hyderabad|Chennai|Kolkata|Noida|Gurgaon|Gurugram|Remote)\b", line, re.IGNORECASE)
        if match:
            location = match.group(1)
            break

    return {
        "name": name,
        "headline": headline,
        "email": email.group(0) if email else "",
        "phone": phone,
        "location": location,
        "links": links,
    }


def _parse_skills(lines: list[str], full_text: str) -> list[str]:
    skills: list[str] = []
    for line in lines:
        cleaned = BULLET_RE.sub("", line)
        for token in re.split(r"[,;|/•·]|\s{2,}", cleaned):
            token = token.strip(" .-–—")
            if 1 < len(token) <= 30:
                canonical = canonicalise(token)
                if canonical and canonical not in skills:
                    skills.append(canonical)
    for skill in find_skills(full_text):
        if skill not in skills:
            skills.append(skill)
    return skills


def _parse_experience(lines: list[str]) -> list[dict]:
    entries: list[dict] = []
    current: dict | None = None
    pending_heading: str = ""

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        date_match = DATE_RANGE_RE.search(stripped)
        if date_match:
            heading = stripped[: date_match.start()].strip(" -–—|,")
            if not heading:
                heading = pending_heading
            parts = re.split(r"\s+[—–|-]\s+|\s+at\s+|\s*,\s*", heading, maxsplit=1)
            title = parts[0].strip() if parts else ""
            org = parts[1].strip() if len(parts) > 1 else ""
            current = {
                "title": title,
                "org": org,
                "location": "",
                "start": date_match.group(1).strip(),
                "end": date_match.group(2).strip(),
                "bullets": [],
            }
            entries.append(current)
            pending_heading = ""
            continue
        if BULLET_RE.match(stripped):
            bullet = BULLET_RE.sub("", stripped).strip()
            if current is not None and bullet:
                current["bullets"].append(bullet)
            continue
        if len(stripped) <= 90 and not stripped.endswith("."):
            pending_heading = stripped
    return entries


def _parse_projects(lines: list[str]) -> list[dict]:
    projects: list[dict] = []
    current: dict | None = None
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if BULLET_RE.match(stripped):
            bullet = BULLET_RE.sub("", stripped).strip()
            if current is not None and bullet:
                current["bullets"].append(bullet)
            continue
        if len(stripped) <= 100:
            link = URL_RE.search(stripped)
            name = stripped
            if link:
                name = stripped[: link.start()].strip(" -–—|:")
            name = re.sub(r"\s*[|—–-]\s*$", "", name)
            current = {
                "name": name[:80],
                "link": link.group(0) if link else "",
                "stack": [],
                "bullets": [],
            }
            projects.append(current)
    return projects


def _parse_education(lines: list[str]) -> list[dict]:
    """Education entries usually put the dates on the line under the degree, so
    look at the next couple of lines for them too."""
    entries: list[dict] = []
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        if any(hint in stripped.lower() for hint in DEGREE_HINTS):
            date_match = DATE_RANGE_RE.search(stripped)
            if not date_match:
                for follow in lines[index + 1: index + 3]:
                    date_match = DATE_RANGE_RE.search(follow)
                    if date_match:
                        break
            org_match = re.search(r"(?:—|–| - |\bat\b|\bfrom\b)\s*([A-Z][A-Za-z .&']{3,60})", stripped) or re.search(
                r",\s*([A-Z][A-Za-z .&']{3,60})", stripped
            )
            degree = stripped[:160]
            org = org_match.group(1).strip() if org_match else ""
            if org and org.lower() in degree.lower():
                # "MCA - Amity University" should not come out as
                # "MCA - Amity University — Amity University" in the resume.
                degree = re.sub(
                    r"\s*(?:—|–| - |,|\bat\b|\bfrom\b)\s*" + re.escape(org) + r"\s*$",
                    "",
                    degree,
                    flags=re.IGNORECASE,
                ).strip(" ,-–—")
            entries.append(
                {
                    "degree": degree,
                    "org": org,
                    "start": date_match.group(1) if date_match else "",
                    "end": date_match.group(2) if date_match else "",
                    "details": "",
                }
            )
    return entries


def _parse_certifications(lines: list[str]) -> list[dict]:
    from .certificate_parse import parse_certificate_text

    entries: list[dict] = []
    for line in lines:
        stripped = BULLET_RE.sub("", line).strip()
        if not stripped or len(stripped) < 4:
            continue
        parsed = parse_certificate_text(stripped)
        title = parsed["title"] or stripped[:120]
        issuer = parsed["issuer"]
        date = parsed["date"]
        # A single-line entry often reads "Title - Issuer - Date"; split it so the
        # fields land in the right places.
        if " - " in title:
            parts = [part.strip() for part in title.split(" - ") if part.strip()]
            title = parts[0]
            for part in parts[1:]:
                if not date and re.search(r"\b(19|20)\d{2}\b", part):
                    date = part
                elif not issuer:
                    issuer = part
        entries.append(
            {
                "title": title[:120],
                "issuer": issuer,
                "date": date,
                "credential_id": parsed["credential_id"],
                "url": parsed["url"],
            }
        )
    return entries


def parse_resume(text: str) -> dict:
    lines = [line.rstrip() for line in text.splitlines()]
    sections = _split_sections(lines)
    contact = _contact(text, sections.get("header", []))
    warnings: list[str] = []

    summary = " ".join(line.strip() for line in sections.get("summary", []) if line.strip())[:800]
    skills = _parse_skills(sections.get("skills", []), text)
    experience = _parse_experience(sections.get("experience", []))
    projects = _parse_projects(sections.get("projects", []))
    education = _parse_education(sections.get("education", []))
    certifications = _parse_certifications(sections.get("certifications", []))
    languages = [
        token.strip()
        for line in sections.get("languages", [])
        for token in re.split(r"[,;|•]", BULLET_RE.sub("", line))
        if token.strip()
    ][:8]

    if not contact["email"]:
        warnings.append("No email address was found. Add one before saving.")
    if not experience:
        warnings.append("No work experience was detected. Add entries manually if you have any.")
    if not skills:
        warnings.append("No skills were detected. Add them manually.")
    if not education:
        warnings.append("No education entries were detected.")

    draft = {
        "contact": contact,
        "summary": summary,
        "skills": skills,
        "experience": experience,
        "projects": projects,
        "education": education,
        "certifications": certifications,
        "languages": languages,
    }
    return {"draft": draft, "warnings": warnings}
