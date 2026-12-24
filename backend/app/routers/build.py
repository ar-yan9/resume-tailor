"""Build a tailored resume and score it."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import AccessEvent, Application, User
from ..schemas import BuildOut, BuildRequest, ProfileData, ScoreItem
from ..services.build import build_document
from ..services.bullets import rewrite_bullets
from ..services.cover_letter import build_cover_letter
from ..services.rubric import evaluate
from ..services.stargate import StarUnavailable, ensure_baseline, gate_detail, requires_gate
from .profile import load_profile

router = APIRouter(prefix="/api/build", tags=["build"])


@router.post("", response_model=BuildOut)
def build(
    payload: BuildRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if requires_gate(user):
        try:
            ensure_baseline(user, db)
        except StarUnavailable:
            # The gate still applies; the popup shows the baseline once GitHub answers.
            pass
        raise HTTPException(status_code=403, detail=gate_detail(user))

    profile = load_profile(db, user)
    data = ProfileData.model_validate(profile.data or {}).model_dump()

    analysis: dict = {}
    if payload.application_id:
        app = db.get(Application, payload.application_id)
        if not app or app.user_id != user.id:
            raise HTTPException(status_code=404, detail="Application not found")
        analysis = app.analysis or {}

    document = build_document(
        data,
        analysis,
        include=payload.include,
        summary_override=payload.summary_override,
    )
    result = evaluate(document, analysis, payload.template)
    user.builds_used += 1
    db.add(AccessEvent(user_id=user.id, ip_hash=user.last_ip_hash or "", action="resume.build"))
    db.commit()
    return BuildOut(
        document=document,
        score=result["score"],
        threshold=result["threshold"],
        breakdown=[ScoreItem(**item) for item in result["breakdown"]],
        missing_keywords=result["missing_keywords"],
        suggestions=result["suggestions"],
    )


class BulletIn(BaseModel):
    bullets: list[str] = Field(default_factory=list)


@router.post("/bullets")
def bullets(payload: BulletIn, user: User = Depends(get_current_user)):
    return {"suggestions": rewrite_bullets(payload.bullets[:60])}


class CoverLetterIn(BaseModel):
    application_id: int | None = None


@router.post("/cover-letter")
def cover_letter(
    payload: CoverLetterIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = load_profile(db, user)
    data = ProfileData.model_validate(profile.data or {}).model_dump()
    analysis: dict = {}
    company = ""
    role = ""
    if payload.application_id:
        app = db.get(Application, payload.application_id)
        if not app or app.user_id != user.id:
            raise HTTPException(status_code=404, detail="Application not found")
        analysis = app.analysis or {}
        company = app.company
        role = app.role_title
    text = build_cover_letter(data, analysis, company=company, role_title=role)
    db.add(AccessEvent(user_id=user.id, ip_hash=user.last_ip_hash or "", action="cover_letter.build"))
    db.commit()
    return {"text": text}
