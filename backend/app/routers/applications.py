"""Job descriptions the user is tailoring for."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import AccessEvent, Application, User, utcnow
from ..schemas import ApplicationIn, ApplicationOut
from ..services.jd_parse import parse_jd
from ..services.skills import canonicalise

router = APIRouter(prefix="/api/applications", tags=["applications"])


def _out(app: Application) -> ApplicationOut:
    return ApplicationOut(
        id=app.id,
        company=app.company,
        role_title=app.role_title,
        jd_text=app.jd_text,
        analysis=app.analysis or {},
        created_at=app.created_at.isoformat(),
        updated_at=app.updated_at.isoformat(),
    )


def _gaps(analysis: dict, profile_data: dict) -> dict:
    have = {canonicalise(str(s)) for s in profile_data.get("skills") or [] if str(s).strip()}
    missing_must = [item["skill"] for item in analysis.get("must_have", []) if item["skill"] not in have]
    missing_nice = [item["skill"] for item in analysis.get("nice_to_have", []) if item["skill"] not in have]
    covered = [item["skill"] for item in analysis.get("must_have", []) if item["skill"] in have]
    return {"missing_must": missing_must, "missing_nice": missing_nice, "covered_must": covered}


@router.post("/analyse")
def analyse(payload: ApplicationIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from .profile import load_profile
    from ..schemas import ProfileData

    analysis = parse_jd(payload.jd_text)
    profile = load_profile(db, user)
    data = ProfileData.model_validate(profile.data or {})
    return {"analysis": analysis, "gaps": _gaps(analysis, data.model_dump())}


@router.get("", response_model=list[ApplicationOut])
def list_applications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Application).where(Application.user_id == user.id).order_by(Application.created_at.desc())
    ).all()
    return [_out(app) for app in rows]


@router.post("", response_model=ApplicationOut)
def create_application(
    payload: ApplicationIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = parse_jd(payload.jd_text)
    app = Application(
        user_id=user.id,
        company=payload.company.strip() or analysis.get("company", ""),
        role_title=payload.role_title.strip() or analysis.get("role_title", ""),
        jd_text=payload.jd_text,
        analysis=analysis,
    )
    db.add(app)
    db.add(AccessEvent(user_id=user.id, ip_hash=user.last_ip_hash or "", action="application.create"))
    db.commit()
    return _out(app)


@router.get("/{application_id}", response_model=ApplicationOut)
def get_application(
    application_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    app = db.get(Application, application_id)
    if not app or app.user_id != user.id:
        raise HTTPException(status_code=404, detail="Application not found")
    return _out(app)


@router.patch("/{application_id}", response_model=ApplicationOut)
def update_application(
    application_id: int,
    payload: ApplicationIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app = db.get(Application, application_id)
    if not app or app.user_id != user.id:
        raise HTTPException(status_code=404, detail="Application not found")
    app.company = payload.company.strip()
    app.role_title = payload.role_title.strip()
    if payload.jd_text != app.jd_text:
        app.jd_text = payload.jd_text
        app.analysis = parse_jd(payload.jd_text)
    app.updated_at = utcnow()
    db.commit()
    return _out(app)


@router.delete("/{application_id}")
def delete_application(
    application_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    app = db.get(Application, application_id)
    if not app or app.user_id != user.id:
        raise HTTPException(status_code=404, detail="Application not found")
    db.delete(app)
    db.commit()
    return {"ok": True}
