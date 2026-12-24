"""Saved resume versions, one per application."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import AccessEvent, ResumeVersion, User
from ..schemas import VersionDetail, VersionIn, VersionOut

router = APIRouter(prefix="/api/versions", tags=["versions"])


def _out(version: ResumeVersion) -> VersionOut:
    return VersionOut(
        id=version.id,
        application_id=version.application_id,
        label=version.label,
        template=version.template,
        score=version.score,
        created_at=version.created_at.isoformat(),
    )


@router.get("", response_model=list[VersionOut])
def list_versions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(ResumeVersion)
        .where(ResumeVersion.user_id == user.id)
        .order_by(ResumeVersion.created_at.desc())
    ).all()
    return [_out(row) for row in rows]


@router.post("", response_model=VersionOut, status_code=201)
def save_version(
    payload: VersionIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    version = ResumeVersion(
        user_id=user.id,
        application_id=payload.application_id,
        label=payload.label,
        template=payload.template,
        document=payload.document,
        score=payload.score,
        breakdown=payload.breakdown,
    )
    db.add(version)
    db.add(AccessEvent(user_id=user.id, ip_hash=user.last_ip_hash or "", action="version.save"))
    db.commit()
    return _out(version)


@router.get("/{version_id}", response_model=VersionDetail)
def get_version(version_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    version = db.get(ResumeVersion, version_id)
    if not version or version.user_id != user.id:
        raise HTTPException(status_code=404, detail="Version not found")
    return VersionDetail(
        **_out(version).model_dump(),
        document=version.document,
        breakdown=version.breakdown,
    )


@router.delete("/{version_id}")
def delete_version(version_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    version = db.get(ResumeVersion, version_id)
    if not version or version.user_id != user.id:
        raise HTTPException(status_code=404, detail="Version not found")
    db.delete(version)
    db.commit()
    return {"ok": True}
