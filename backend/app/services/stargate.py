"""The star gate.

The first build is free. Every build after that, and every export, asks the
user to star the repository first. The check compares the repository's star
count with the count from the moment the popup appeared: it proves the number
went up, not who starred. Knowing the person would need their GitHub sign-in,
and the app says so instead of pretending.
"""

from __future__ import annotations

import httpx
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import User


class StarUnavailable(Exception):
    """GitHub did not answer with a usable count (offline, slow, rate limited)."""


def current_stars(repo: str | None = None) -> int:
    repo = repo or get_settings().github_repo
    try:
        with httpx.Client() as client:
            response = client.get(
                f"https://api.github.com/repos/{repo}",
                headers={"Accept": "application/vnd.github+json", "User-Agent": "resume-tailor"},
                timeout=6.0,
            )
    except httpx.HTTPError as exc:
        raise StarUnavailable("GitHub did not answer") from exc
    if response.status_code != 200:
        raise StarUnavailable(f"GitHub answered with status {response.status_code}")
    try:
        return int(response.json().get("stargazers_count") or 0)
    except (ValueError, AttributeError) as exc:
        raise StarUnavailable("GitHub sent an unexpected answer") from exc


# One complete free run: the first build and the first download of it. After
# that the gate applies to both actions.
FREE_USES = 2


def uses_used(user: User) -> int:
    return user.builds_used + user.exports_used


def requires_gate(user: User) -> bool:
    if user.role == "admin":
        return False
    return uses_used(user) >= FREE_USES and not user.star_unlocked


def gate_detail(user: User) -> dict:
    return {
        "code": "star_gate",
        "repo": get_settings().github_repo,
        "baseline": user.star_baseline,
        "builds_used": user.builds_used,
        "uses_used": uses_used(user),
        "message": "The first build is free. Star the repository to keep going.",
    }


def ensure_baseline(user: User, db: Session) -> int | None:
    """Capture the star count the first time the gate is shown."""
    if user.star_baseline is not None:
        return user.star_baseline
    try:
        user.star_baseline = current_stars()
    except StarUnavailable:
        return None
    db.commit()
    return user.star_baseline


def check(user: User, db: Session) -> dict:
    """Compare now against the baseline. Raises StarUnavailable on a failed call."""
    if user.star_unlocked:
        return {"passed": True, "baseline": user.star_baseline, "current": user.star_baseline}
    if user.star_baseline is None:
        user.star_baseline = current_stars()
        db.commit()
        return {
            "passed": False,
            "baseline": user.star_baseline,
            "current": user.star_baseline,
            "reason": "baseline_set",
        }
    current = current_stars()
    if current > user.star_baseline:
        user.star_unlocked = True
        db.commit()
        return {"passed": True, "baseline": user.star_baseline, "current": current}
    return {
        "passed": False,
        "baseline": user.star_baseline,
        "current": current,
        "reason": "count_not_up",
    }
