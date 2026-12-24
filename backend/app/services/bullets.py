"""Bullet analysis: action verbs, numbers, and suggestions that invent nothing."""

from __future__ import annotations

import re

ACTION_VERBS = {
    "achieved", "added", "adapted", "administered", "analysed", "analyzed", "architected", "assembled",
    "audited", "authored", "automated", "benchmarked", "boosted", "built", "centralised",
    "centralized", "championed", "coached", "collaborated", "compiled", "composed",
    "configured", "consolidated", "contributed", "converted", "coordinated", "created",
    "cut", "debugged", "decreased", "defined", "delivered", "deployed", "designed",
    "developed", "diagnosed", "directed", "documented", "doubled", "drove", "earned",
    "eliminated", "enabled", "engineered", "enhanced", "established", "evaluated",
    "executed", "expanded", "facilitated", "fixed", "forecast", "formed", "founded",
    "generated", "grew", "guided", "halved", "hardened", "headed", "identified",
    "implemented", "improved", "increased", "initiated", "installed", "integrated",
    "introduced", "investigated", "launched", "led", "leveraged", "maintained", "managed",
    "mapped", "migrated", "modelled", "modeled", "monitored", "moved", "negotiated",
    "operated", "optimised", "optimized", "orchestrated", "organised", "organized",
    "overhauled", "owned", "packaged", "partnered", "performed", "pioneered", "planned",
    "prepared", "presented", "prevented", "prioritised", "prioritized", "produced",
    "programmed", "prototyped", "published", "ran", "rebuilt", "reduced", "refactored",
    "released", "removed", "reorganised", "reorganized", "replaced", "researched",
    "resolved", "restructured", "reviewed", "revamped", "saved", "scaled", "scoped",
    "scripted", "secured", "shipped", "simplified", "solved", "spearheaded", "standardised",
    "standardized", "stored", "streamlined", "strengthened", "supervised", "supported", "tested",
    "trained", "transformed", "triaged", "assessed", "curated", "drafted", "mentored", "translated", "trimmed", "tuned", "unified", "upgraded",
    "validated", "verified", "wrote", "extended", "instrumented", "profiled", "containerised", "containerized",
}

WEAK_OPENERS = {
    "responsible for": "Owned",
    "worked on": "Built",
    "worked with": "Collaborated with",
    "helped": "Supported",
    "helped with": "Supported",
    "assisted": "Supported",
    "assisted with": "Supported",
    "involved in": "Contributed to",
    "handled": "Managed",
    "did": "Delivered",
    "was responsible for": "Owned",
    "participated in": "Contributed to",
    "duties included": "Delivered",
}

# What kind of verb fits a bullet, based on what it talks about.
CONTEXT_VERBS = (
    (("api", "endpoint", "service", "backend", "server"), "Built"),
    (("test", "qa", "coverage"), "Tested"),
    (("bug", "issue", "fix", "error"), "Fixed"),
    (("deploy", "ci", "pipeline", "docker", "kubernetes", "release"), "Automated"),
    (("design", "ui", "ux", "interface", "layout"), "Designed"),
    (("database", "schema", "query", "sql", "data"), "Modelled"),
    (("security", "vulnerab", "audit", "auth"), "Hardened"),
    (("team", "mentor", "junior", "review"), "Led"),
    (("doc", "readme", "guide"), "Documented"),
    (("monitor", "log", "alert", "dashboard"), "Monitored"),
    (("performance", "latency", "speed", "optimi"), "Optimised"),
    (("research", "paper", "study"), "Researched"),
)

NUMBER_RE = re.compile(r"\d|%|₹|\$|€|£")


def first_word(text: str) -> str:
    match = re.match(r"\s*([A-Za-z][A-Za-z\-']*)", text or "")
    return match.group(1).lower() if match else ""


def has_number(text: str) -> bool:
    return bool(NUMBER_RE.search(text or ""))


def starts_with_action_verb(text: str) -> bool:
    return first_word(text) in ACTION_VERBS


def weak_opener(text: str) -> str | None:
    lowered = (text or "").strip().lower()
    for opener in sorted(WEAK_OPENERS, key=len, reverse=True):
        if lowered.startswith(opener):
            return opener
    return None


def _context_verb(text: str) -> str:
    lowered = (text or "").lower()
    for keywords, verb in CONTEXT_VERBS:
        if any(keyword in lowered for keyword in keywords):
            return verb
    return "Delivered"


def analyse_bullet(text: str) -> dict:
    stripped = (text or "").strip()
    reasons: list[str] = []
    suggestion = stripped
    opener = weak_opener(stripped)
    if opener:
        remainder = stripped[len(opener):].lstrip(" :")
        suggestion = f"{WEAK_OPENERS[opener]} {remainder}"
        reasons.append(f"Replace the weak opener '{opener}' with a verb.")
    elif stripped and not starts_with_action_verb(stripped):
        suggestion = f"{_context_verb(stripped)} {stripped[0].lower() + stripped[1:]}"
        reasons.append("Start the bullet with an action verb.")
    if stripped and not has_number(stripped):
        reasons.append("Add a real number you can defend (users, %, ms, rows, hours saved).")
    return {
        "original": stripped,
        "suggestion": suggestion.strip(),
        "starts_with_verb": starts_with_action_verb(stripped),
        "has_number": has_number(stripped),
        "reasons": reasons,
        "needs_metric": bool(stripped) and not has_number(stripped),
    }


def rewrite_bullets(bullets: list[str]) -> list[dict]:
    return [analyse_bullet(bullet) for bullet in bullets or [] if (bullet or "").strip()]


def all_bullets(document: dict) -> list[str]:
    bullets: list[str] = []
    for section in ("experience", "projects"):
        for entry in document.get(section) or []:
            bullets.extend([b for b in (entry.get("bullets") or []) if (b or "").strip()])
    return bullets


def bullet_stats(document: dict) -> dict:
    bullets = all_bullets(document)
    if not bullets:
        return {"count": 0, "quantified": 0, "with_verb": 0, "quantified_share": 0.0, "verb_share": 0.0}
    quantified = sum(1 for b in bullets if has_number(b))
    with_verb = sum(1 for b in bullets if starts_with_action_verb(b))
    return {
        "count": len(bullets),
        "quantified": quantified,
        "with_verb": with_verb,
        "quantified_share": quantified / len(bullets),
        "verb_share": with_verb / len(bullets),
    }
