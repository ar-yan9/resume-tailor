"""The ATS readiness rubric.

There is no universal ATS score. This is a fixed, published checklist: every
point comes from a rule written down here and shown in the app, so the number
means something specific and can be argued with.
"""

from __future__ import annotations

import re

from .bullets import bullet_stats
from .jd_parse import keyword_weight_map
from .skills import canonicalise, find_skills
from .stuffing import analyse as analyse_stuffing
from .stuffing import document_text, word_count

THRESHOLD = 95
ALLOWED_TEMPLATES = {"classic", "compact", "modern"}

MAX_POINTS = {
    "contact_block": 8.0,
    "standard_headings": 8.0,
    "single_column": 6.0,
    "parseable_text": 4.0,
    "keyword_coverage": 26.0,
    "quantified_bullets": 16.0,
    "action_verbs": 8.0,
    "dates": 10.0,
    "length": 4.0,
    "no_stuffing": 10.0,
}

LABELS = {
    "contact_block": "Contact block",
    "standard_headings": "Standard section headings",
    "single_column": "Single column layout",
    "parseable_text": "Machine-readable text",
    "keyword_coverage": "Job keyword coverage",
    "quantified_bullets": "Bullets with numbers",
    "action_verbs": "Bullets start with action verbs",
    "dates": "Dates on every entry",
    "length": "Length",
    "no_stuffing": "No keyword stuffing",
}


def _present_end(value: str) -> bool:
    return bool(value) and value.strip().lower() in {"present", "current", "now", "ongoing", "today"}


def evaluate(document: dict, analysis: dict | None = None, template: str = "classic") -> dict:
    analysis = analysis or {}
    weights = keyword_weight_map(analysis)
    text = document_text(document)
    found = set(find_skills(text))
    skills_list = [canonicalise(str(s)) for s in document.get("skills") or [] if str(s).strip()]
    found |= {s for s in skills_list if s}

    breakdown: list[dict] = []
    suggestions: list[str] = []

    # 1. Contact block
    contact = document.get("contact") or {}
    contact_fields = {
        "name": bool((contact.get("name") or "").strip()),
        "email": bool((contact.get("email") or "").strip()),
        "phone": bool((contact.get("phone") or "").strip()),
        "location": bool((contact.get("location") or "").strip()),
    }
    contact_score = sum(2.0 for ok in contact_fields.values() if ok)
    missing_contact = [key for key, ok in contact_fields.items() if not ok]
    breakdown.append(
        {
            "key": "contact_block",
            "label": LABELS["contact_block"],
            "score": contact_score,
            "max_score": MAX_POINTS["contact_block"],
            "detail": "Name, email, phone and location are each worth 2 points."
            + (f" Missing: {', '.join(missing_contact)}." if missing_contact else ""),
        }
    )
    if missing_contact:
        suggestions.append(f"Add these to the contact block: {', '.join(missing_contact)}.")

    # 2. Standard headings
    slots = {
        "Summary": bool((document.get("summary") or "").strip()),
        "Skills": bool(skills_list),
        "Experience or Projects": bool(document.get("experience") or document.get("projects")),
        "Education": bool(document.get("education")),
        "Certifications": bool(document.get("certifications")),
    }
    per_slot = MAX_POINTS["standard_headings"] / len(slots)
    headings_score = sum(per_slot for ok in slots.values() if ok)
    missing_slots = [name for name, ok in slots.items() if not ok]
    breakdown.append(
        {
            "key": "standard_headings",
            "label": LABELS["standard_headings"],
            "score": round(headings_score, 2),
            "max_score": MAX_POINTS["standard_headings"],
            "detail": "Parsers look for the usual headings: Summary, Skills, Experience, Education, "
            "Certifications."
            + (f" Empty: {', '.join(missing_slots)}." if missing_slots else ""),
        }
    )
    if missing_slots:
        suggestions.append(f"Fill in these sections: {', '.join(missing_slots)}.")

    # 3. Single column
    single_score = MAX_POINTS["single_column"] if template in ALLOWED_TEMPLATES else 0.0
    breakdown.append(
        {
            "key": "single_column",
            "label": LABELS["single_column"],
            "score": single_score,
            "max_score": MAX_POINTS["single_column"],
            "detail": "Every template here is one column with no text boxes or side panels, which is "
            "what parsers read cleanly.",
        }
    )

    # 4. Parseable text
    breakdown.append(
        {
            "key": "parseable_text",
            "label": LABELS["parseable_text"],
            "score": MAX_POINTS["parseable_text"],
            "max_score": MAX_POINTS["parseable_text"],
            "detail": "The PDF is exported as real text, not an image, and has no tables or graphics.",
        }
    )

    # 5. Keyword coverage
    if weights:
        total_weight = sum(weights.values())
        matched_weight = sum(w for k, w in weights.items() if k in found)
        coverage = matched_weight / total_weight if total_weight else 0.0
        missing_keywords = sorted(
            (k for k in weights if k not in found), key=lambda k: -weights[k]
        )
    else:
        coverage = 0.0
        missing_keywords = []
    keyword_score = MAX_POINTS["keyword_coverage"] * coverage
    breakdown.append(
        {
            "key": "keyword_coverage",
            "label": LABELS["keyword_coverage"],
            "score": round(keyword_score, 2),
            "max_score": MAX_POINTS["keyword_coverage"],
            "detail": (
                f"{coverage * 100:.0f}% of the job's weighted keywords appear in the resume. "
                "Must-have keywords count fully, nice-to-haves at about a third."
                if weights
                else "Paste a job description to score this."
            ),
        }
    )
    if not weights:
        suggestions.append("Paste the job description so keyword coverage can be scored.")
    elif missing_keywords:
        suggestions.append(
            "Keywords missing from the resume: "
            + ", ".join(missing_keywords[:12])
            + ". Add only the ones that are actually true for you."
        )

    # 6. Quantified bullets
    stats = bullet_stats(document)
    quant_score = MAX_POINTS["quantified_bullets"] * stats["quantified_share"]
    breakdown.append(
        {
            "key": "quantified_bullets",
            "label": LABELS["quantified_bullets"],
            "score": round(quant_score, 2),
            "max_score": MAX_POINTS["quantified_bullets"],
            "detail": (
                f"{stats['quantified']} of {stats['count']} bullets contain a number."
                if stats["count"]
                else "There are no bullets to check yet."
            ),
        }
    )
    if stats["count"] and stats["quantified"] < stats["count"]:
        suggestions.append(
            f"Add a real number to {stats['count'] - stats['quantified']} more bullet(s). "
            "Do not make a number up: use something you can explain."
        )

    # 7. Action verbs
    verb_score = MAX_POINTS["action_verbs"] * stats["verb_share"]
    breakdown.append(
        {
            "key": "action_verbs",
            "label": LABELS["action_verbs"],
            "score": round(verb_score, 2),
            "max_score": MAX_POINTS["action_verbs"],
            "detail": (
                f"{stats['with_verb']} of {stats['count']} bullets start with an action verb."
                if stats["count"]
                else "There are no bullets to check yet."
            ),
        }
    )
    if stats["count"] and stats["with_verb"] < stats["count"]:
        suggestions.append(
            f"Start {stats['count'] - stats['with_verb']} more bullet(s) with an action verb "
            "such as Built, Implemented or Reduced."
        )

    # 8. Dates
    dated_entries = (document.get("experience") or []) + (document.get("education") or [])
    if dated_entries:
        with_dates = sum(
            1
            for entry in dated_entries
            if (entry.get("start") or "").strip()
            and ((entry.get("end") or "").strip() or _present_end(entry.get("end") or ""))
        )
        dates_score = MAX_POINTS["dates"] * (with_dates / len(dated_entries))
    else:
        with_dates = 0
        dates_score = 0.0
    breakdown.append(
        {
            "key": "dates",
            "label": LABELS["dates"],
            "score": round(dates_score, 2),
            "max_score": MAX_POINTS["dates"],
            "detail": (
                f"{with_dates} of {len(dated_entries)} entries have a start and end date."
                if dated_entries
                else "No experience or education entries yet."
            ),
        }
    )
    if dated_entries and with_dates < len(dated_entries):
        suggestions.append("Give every experience and education entry a start and end date.")

    # 9. Length
    words = word_count(text)
    if 250 <= words <= 800:
        length_score = MAX_POINTS["length"]
    elif 200 <= words < 250 or 800 < words <= 900:
        length_score = MAX_POINTS["length"] / 2
    else:
        length_score = 0.0
    breakdown.append(
        {
            "key": "length",
            "label": LABELS["length"],
            "score": round(length_score, 2),
            "max_score": MAX_POINTS["length"],
            "detail": f"{words} words. One page is roughly 250-800 words.",
        }
    )
    if words < 250:
        suggestions.append("The resume is short. Add detail to your bullets and sections.")
    elif words > 800:
        suggestions.append("The resume is long. Cut it to one page worth of content.")

    # 10. No stuffing
    stuffing = analyse_stuffing(document, weights)
    stuffing_score = max(0.0, MAX_POINTS["no_stuffing"] - stuffing["penalty"])
    breakdown.append(
        {
            "key": "no_stuffing",
            "label": LABELS["no_stuffing"],
            "score": round(stuffing_score, 2),
            "max_score": MAX_POINTS["no_stuffing"],
            "detail": "Keyword density is "
            f"{stuffing['density'] * 100:.1f}% of words"
            + (f", with {stuffing['skill_count']} skills listed." if stuffing["skill_count"] else ".")
            + (" " + " ".join(stuffing["flags"]) if stuffing["flags"] else " No stuffing found."),
        }
    )
    suggestions.extend(stuffing["flags"])

    score = int(round(sum(item["score"] for item in breakdown)))
    score = max(0, min(100, score))

    return {
        "score": score,
        "threshold": THRESHOLD,
        "breakdown": breakdown,
        "missing_keywords": missing_keywords[:25],
        "suggestions": suggestions,
        "stuffing": stuffing,
        "word_count": words,
    }
