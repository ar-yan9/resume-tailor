"""Sign up, sign in, sign out."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import client_ip, get_current_user
from ..models import AccessEvent, Profile, User
from ..schemas import LoginRequest, SignupRequest, UserOut
from ..security import (
    create_session_token,
    hash_ip,
    hash_password,
    login_throttle,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _set_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        settings.cookie_name,
        token,
        max_age=settings.session_days * 24 * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


def _user_out(user: User) -> UserOut:
    return UserOut(id=user.id, email=user.email, name=user.name, role=user.role)


@router.post("/signup", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        name=payload.name.strip(),
        role="user",
        login_count=1,
        last_ip_hash=hash_ip(client_ip(request)),
    )
    db.add(user)
    db.flush()
    db.add(Profile(user_id=user.id, data={}))
    db.add(AccessEvent(user_id=user.id, ip_hash=hash_ip(client_ip(request)), action="signup"))
    db.commit()
    _set_cookie(response, create_session_token(user.id, user.role))
    return _user_out(user)


@router.post("/login", response_model=UserOut)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    ip_hash = hash_ip(client_ip(request))
    if login_throttle.blocked(email, ip_hash):
        raise HTTPException(status_code=429, detail="Too many attempts. Wait 15 minutes and try again.")
    user = db.scalar(select(User).where(User.email == email))
    if not user or not verify_password(user.password_hash, payload.password):
        login_throttle.record_failure(email, ip_hash)
        raise HTTPException(status_code=401, detail="Wrong email or password")
    login_throttle.reset(email, ip_hash)
    user.login_count += 1
    user.last_ip_hash = ip_hash
    from ..models import utcnow

    user.last_login_at = utcnow()
    db.add(AccessEvent(user_id=user.id, ip_hash=ip_hash, action="login"))
    db.commit()
    _set_cookie(response, create_session_token(user.id, user.role))
    return _user_out(user)


@router.post("/logout")
def logout(response: Response):
    settings = get_settings()
    response.delete_cookie(settings.cookie_name, path="/")
    return {"ok": True}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return _user_out(user)
