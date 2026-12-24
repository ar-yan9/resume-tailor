"""FastAPI application: API routes plus the built frontend."""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import select

from .config import get_settings
from .db import Base, SessionLocal, engine
from .models import User
from .routers import admin, applications, auth, build, exports, imports, meta, profile, versions
from .security import hash_password

logger = logging.getLogger("resume_tailor")

settings = get_settings()
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def seed_admin() -> None:
    if not (settings.admin_email and settings.admin_password):
        return
    with SessionLocal() as db:
        email = settings.admin_email.lower().strip()
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                email=email,
                password_hash=hash_password(settings.admin_password),
                name="Owner",
                role="admin",
            )
            db.add(user)
        else:
            user.role = "admin"
            user.password_hash = hash_password(settings.admin_password)
        db.commit()


def create_app() -> FastAPI:
    settings.check_production_safety()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=(
            "A resume builder that scores against a published rubric. "
            "It is not an ATS and does not predict hiring outcomes."
        ),
    )

    if not settings.is_production:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        return response

    for router in (
        auth.router,
        profile.router,
        applications.router,
        build.router,
        imports.router,
        versions.router,
        exports.router,
        admin.router,
        meta.router,
    ):
        app.include_router(router)

    @app.get("/api/health")
    def health():
        return {"status": "ok", "app": settings.app_name}

    if FRONTEND_DIST.exists():

        @app.get("/{full_path:path}", include_in_schema=False)
        def spa(full_path: str):
            if full_path.startswith("api/"):
                return JSONResponse({"detail": "Not found"}, status_code=404)
            candidate = FRONTEND_DIST / full_path
            if full_path and candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(FRONTEND_DIST / "index.html")

    @app.on_event("startup")
    def on_startup() -> None:
        Base.metadata.create_all(bind=engine)
        seed_admin()
        logger.info("Resume Tailor started")

    return app


app = create_app()
