"""Read a certificate's text and pull out the fields a resume needs."""

from __future__ import annotations

import re

KNOWN_ISSUERS = (
    "Coursera", "Udemy", "edX", "IBM", "Microsoft", "Google", "AWS", "Amazon Web Services",
    "Cisco", "Oracle", "Meta", "NPTEL", "NVIDIA", "Red Hat", "CompTIA", "ISC2", "(ISC)²",
    "Forage", "Unstop", "Scaler", "Internshala", "HackerRank", "freeCodeCamp", "Udacity",
    "LinkedIn Learning", "Simplilearn", "Great Learning", "IIT", "NIT", "Amity University",
    "IJSRED", "IEEE", "Springer", "Elsevier", "TCS", "Infosys", "Wipro", "Accenture",
    "Skill India", "NSDC", "AICTE", "Ministry of Education", "Palo Alto", "Fortinet",
)

MONTHS = (
    "january|february|march|april|may|june|july|august|september|october|november|december|"
    "jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
)
DATE_PATTERNS = (
    re.compile(rf"\b\d{{1,2}}\s+(?:{MONTHS})\.?,?\s+\d{{4}}\b", re.IGNORECASE),
    re.compile(rf"\b(?:{MONTHS})\.?\s+\d{{1,2}},?\s+\d{{4}}\b", re.IGNORECASE),
    re.compile(rf"\b(?:{MONTHS})\.?\s+\d{{4}}\b", re.IGNORECASE),
    re.compile(r"\b\d{1,2}/\d{1,2}/\d{4}\b"),
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    re.compile(r"\b\d{2}/\d{4}\b"),
)
ID_RE = re.compile(
    r"(?:credential(?:\s*id)?|certificate\s*(?:id|no\.?|number)|serial\s*(?:no\.?|number)|"
    r"verification\s*(?:code|id)|license\s*(?:id|no\.?)|id)\s*[:#\-]?\s*([A-Za-z0-9][A-Za-z0-9\-_/]{4,40})",
    re.IGNORECASE,
)
URL_RE = re.compile(r"https?://[^\s,;)\]]+", re.IGNORECASE)
TITLE_HINTS = (
    "certificate of completion",
    "certificate of achievement",
    "certificate of participation",
    "certificate of publication",
    "certificate of excellence",
    "certificate of appreciation",
    "certificate",
)


def _clean(line: str) -> str:
    return re.sub(r"\s+", " ", line).strip(" .:|-–—")


def _find_date(text: str) -> str:
    best = ""
    for pattern in DATE_PATTERNS:
        for match in pattern.finditer(text):
            candidate = match.group(0).strip()
            # Prefer a full date over a bare month/year.
            if len(candidate) > len(best):
                best = candidate
    return best


def _find_issuer(lines: list[str], text: str) -> str:
    for line in lines:
        for issuer in KNOWN_ISSUERS:
            if issuer.lower() in line.lower():
                return issuer
    for line in lines:
        if re.search(r"\b(Inc\.?|LLC|Ltd\.?|University|Institute|Academy|Technologies|Foundation|Pvt\.?)\b", line):
            cleaned = _clean(line)
            if 3 <= len(cleaned) <= 70:
                return cleaned
    return ""


def _find_title(lines: list[str]) -> str:
    """Certificates put the title either right under the heading line or right
    after "has successfully completed". Both layouts are handled."""
    boilerplate = ("this certifies", "this is to certify", "has successfully", "issued", "date")

    for index, line in enumerate(lines):
        lowered = line.lower().strip(" .:")
        if lowered in TITLE_HINTS:
            for candidate_line in lines[index + 1: index + 3]:
                candidate = _clean(candidate_line)
                if candidate and not any(word in candidate.lower() for word in boilerplate):
                    return candidate[:120]

    joined = "\n".join(lines)
    for pattern in (
        r"successfully completed\s+(?:the\s+)?(?:online\s+)?(?:course\s+)?[\"“']?(.{5,120}?)[\"”']?(?:\n|,| offered|\.)",
        r"for\s+(?:the\s+)?course[s]?[\s:]+(.{5,120}?)(?:\n|\.|,| offered)",
        r"awarded\s+(?:to\s+.{0,60}?\s+)?for\s+(.{5,120}?)(?:\n|\.|,)",
        r"paper\s+titled\s+[\"“'](.{5,140}?)[\"”']",
    ):
        match = re.search(pattern, joined, re.IGNORECASE)
        if match:
            candidate = _clean(match.group(1))
            if candidate and not candidate.lower().startswith(("the online", "the course")):
                return candidate[:120]

    for line in lines:
        lowered = line.lower()
        for hint in TITLE_HINTS:
            if hint in lowered and _clean(line).lower() not in TITLE_HINTS:
                remainder = _clean(re.sub(hint, "", line, flags=re.IGNORECASE))
                if len(remainder) > 4:
                    return remainder[:120]

    candidates = [line for line in lines[: max(4, len(lines) // 2)] if 8 <= len(line) <= 120]
    if candidates:
        return max(candidates, key=len)[:120]
    return ""


def parse_certificate_text(text: str) -> dict:
    lines = [_clean(line) for line in text.splitlines() if line.strip()]
    issuer = _find_issuer(lines, text)
    title = _find_title(lines)
    date = _find_date(text)
    id_match = ID_RE.search(text)
    credential_id = id_match.group(1) if id_match else ""
    url_match = URL_RE.search(text)
    url = url_match.group(0).rstrip(".,;)") if url_match else ""

    warnings: list[str] = []
    if not title:
        warnings.append("Could not read a certificate title. Type it in.")
    if not issuer:
        warnings.append("Could not read the issuer. Type it in.")
    if not date:
        warnings.append("No issue date was found. Add the date from the certificate.")
    if not credential_id:
        warnings.append("No credential ID was found. Add it if the certificate has one.")
    if not url:
        warnings.append("No verification link was found on the certificate.")

    found = sum(1 for value in (title, issuer, date, credential_id) if value)
    confidence = "high" if found >= 3 else "medium" if found == 2 else "low"

    return {
        "title": title,
        "issuer": issuer,
        "date": date,
        "credential_id": credential_id,
        "url": url,
        "confidence": confidence,
        "warnings": warnings,
    }
