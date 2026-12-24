"""Public metadata: rubric definition, repo stars, privacy note."""

from __future__ import annotations

import time

import httpx
from fastapi import APIRouter

from ..config import get_settings
from ..services.rubric import LABELS, MAX_POINTS, THRESHOLD

router = APIRouter(prefix="/api/meta", tags=["meta"])

_star_cache: dict[str, object] = {"at": 0.0, "stars": None}


def rubric_definition() -> list[dict]:
    descriptions = {
        "contact_block": "Name, email, phone and location at the top, in plain text.",
        "standard_headings": "The usual headings a parser looks for: Summary, Skills, Experience, Education, Certifications.",
        "single_column": "One column, no side panels, no text boxes.",
        "parseable_text": "Real text in the PDF, no tables, no images of text.",
        "keyword_coverage": "How much of the job description's weighted keyword list the resume covers.",
        "quantified_bullets": "Share of bullets that contain a real number.",
        "action_verbs": "Share of bullets that start with an action verb.",
        "dates": "Every experience and education entry has a start and end date.",
        "length": "One page worth of content, about 300-750 words.",
        "no_stuffing": "No keyword repeated past the point of reading naturally.",
    }
    return [
        {
            "key": key,
            "label": LABELS[key],
            "max_score": MAX_POINTS[key],
            "description": descriptions[key],
        }
        for key in MAX_POINTS
    ]


@router.get("")
def meta():
    settings = get_settings()
    return {
        "app_name": settings.app_name,
        "threshold": THRESHOLD,
        "rubric": rubric_definition(),
        "repo": settings.github_repo,
        "privacy": (
            "We store your email, a hashed password, the resume details you save, and the job "
            "descriptions you add. Sign-ins and exports are logged with a keyed hash of the IP "
            "address, never the address itself. No third-party analytics, no ad trackers, and "
            "nothing is sent to an AI service."
        ),
    }


@router.get("/stars")
def stars():
    settings = get_settings()
    now = time.time()
    if _star_cache["stars"] is not None and now - float(_star_cache["at"]) < 600:
        return {"repo": settings.github_repo, "stars": _star_cache["stars"]}
    count = None
    try:
        with httpx.Client() as client:
            resp = client.get(
                f"https://api.github.com/repos/{settings.github_repo}",
                headers={"Accept": "application/vnd.github+json", "User-Agent": "resume-tailor"},
                timeout=5.0,
            )
            if resp.status_code == 200:
                count = int(resp.json().get("stargazers_count") or 0)
    except httpx.HTTPError:
        count = None
    if count is not None:
        _star_cache["stars"] = count
        _star_cache["at"] = now
    return {"repo": settings.github_repo, "stars": count if count is not None else _star_cache["stars"]}
