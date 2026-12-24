"""Owner-only usage view. Returns 404 to everyone else, including signed-in users."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import require_admin
from ..models import AccessEvent, Application, ResumeVersion, User
from ..schemas import AdminOverview, AdminUserRow

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/overview", response_model=AdminOverview)
def overview(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    app_counts = dict(
        db.execute(select(Application.user_id, func.count(Application.id)).group_by(Application.user_id)).all()
    )
    version_counts = dict(
        db.execute(
            select(ResumeVersion.user_id, func.count(ResumeVersion.id)).group_by(ResumeVersion.user_id)
        ).all()
    )
    rows = [
        AdminUserRow(
            id=user.id,
            email=user.email,
            name=user.name,
            created_at=user.created_at.isoformat(),
            last_login_at=user.last_login_at.isoformat() if user.last_login_at else None,
            login_count=user.login_count,
            last_ip_hash=user.last_ip_hash,
            applications=app_counts.get(user.id, 0),
            versions=version_counts.get(user.id, 0),
        )
        for user in users
    ]
    recent_rows = db.scalars(
        select(AccessEvent).order_by(AccessEvent.created_at.desc()).limit(50)
    ).all()
    recent = [
        {
            "user_id": row.user_id,
            "ip_hash": row.ip_hash,
            "action": row.action,
            "at": row.created_at.isoformat(),
        }
        for row in recent_rows
    ]
    totals = {
        "users": len(users),
        "active_today": sum(
            1 for user in users if user.last_login_at and user.last_login_at.date() == _today()
        ),
        "applications": sum(app_counts.values()),
        "versions": sum(version_counts.values()),
        "events": db.scalar(select(func.count(AccessEvent.id))) or 0,
    }
    return AdminOverview(users=rows, totals=totals, recent=recent)


def _today():
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).date()
