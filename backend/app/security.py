"""Password hashing, session tokens, IP hashing and login throttling."""

from __future__ import annotations

import hashlib
import hmac
import time
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, VerifyMismatchError

from .config import get_settings

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, ValueError):
        return False


def create_session_token(user_id: int, role: str) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=settings.session_days)).timestamp()),
        "typ": "session",
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_session_token(token: str) -> dict | None:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
    if payload.get("typ") != "session":
        return None
    return payload


def hash_ip(ip: str | None) -> str:
    """Keyed hash so the stored value cannot be reversed by brute force over
    the IPv4 space without the server secret."""
    if not ip:
        return ""
    settings = get_settings()
    digest = hmac.new(
        settings.ip_hash_secret.encode("utf-8"), ip.strip().encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return digest[:24]


class LoginThrottle:
    """Small in-memory limiter: enough for one process, and honest about it."""

    def __init__(self, max_attempts: int = 10, window_seconds: int = 900) -> None:
        self.max_attempts = max_attempts
        self.window = window_seconds
        self._hits: dict[str, list[float]] = {}

    def _key(self, email: str, ip_hash: str) -> str:
        return f"{email.lower()}|{ip_hash}"

    def blocked(self, email: str, ip_hash: str) -> bool:
        now = time.monotonic()
        hits = [t for t in self._hits.get(self._key(email, ip_hash), []) if now - t < self.window]
        self._hits[self._key(email, ip_hash)] = hits
        return len(hits) >= self.max_attempts

    def record_failure(self, email: str, ip_hash: str) -> None:
        now = time.monotonic()
        self._hits.setdefault(self._key(email, ip_hash), []).append(now)

    def reset(self, email: str, ip_hash: str) -> None:
        self._hits.pop(self._key(email, ip_hash), None)


login_throttle = LoginThrottle()
