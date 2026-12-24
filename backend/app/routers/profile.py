"""The user's confirmed profile."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import Profile, User, utcnow
from ..schemas import ProfileData, ProfileOut

router = APIRouter(prefix="/api/profile", tags=["profile"])


def load_profile(db: Session, user: User) -> Profile:
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not profile:
        profile = Profile(user_id=user.id, data={})
        db.add(profile)
        db.commit()
    return profile


@router.get("", response_model=ProfileOut)
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = load_profile(db, user)
    data = ProfileData.model_validate(profile.data or {})
    return ProfileOut(
        data=data,
        updated_at=profile.updated_at.isoformat() if profile.updated_at else None,
    )


@router.put("", response_model=ProfileOut)
def put_profile(
    payload: ProfileData,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = load_profile(db, user)
    profile.data = payload.model_dump()
    profile.updated_at = utcnow()
    db.commit()
    return ProfileOut(data=payload, updated_at=profile.updated_at.isoformat())
