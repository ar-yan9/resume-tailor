"""Download the resume, gated on the rubric score."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import AccessEvent, Application, User
from ..schemas import Template
from ..services.cover_letter import export_filename
from ..services.render_docx import render_docx
from ..services.render_pdf import render_pdf
from ..services.render_txt import render_txt
from ..services.rubric import THRESHOLD, evaluate
from ..services.stargate import StarUnavailable, ensure_baseline, gate_detail, requires_gate

router = APIRouter(prefix="/api/export", tags=["export"])


class ExportIn(BaseModel):
    document: dict
    application_id: int | None = None
    template: Template = "classic"
    cover_letter: bool = False


MEDIA = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "txt": "text/plain; charset=utf-8",
}


@router.post("/{fmt}")
def export(
    fmt: str,
    payload: ExportIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if fmt not in MEDIA:
        raise HTTPException(status_code=404, detail="Unknown format")

    if requires_gate(user):
        try:
            ensure_baseline(user, db)
        except StarUnavailable:
            pass
        raise HTTPException(status_code=403, detail=gate_detail(user))

    analysis: dict = {}
    company = ""
    if payload.application_id:
        app = db.get(Application, payload.application_id)
        if not app or app.user_id != user.id:
            raise HTTPException(status_code=404, detail="Application not found")
        analysis = app.analysis or {}
        company = app.company

    result = evaluate(payload.document, analysis, payload.template)
    if result["score"] < THRESHOLD:
        # The gate is enforced here, on the server, against a fresh score of the
        # document being exported, not on whatever the page displayed.
        raise HTTPException(
            status_code=409,
            detail={
                "message": f"This resume scores {result['score']} on the rubric. Downloads open at {THRESHOLD}.",
                "score": result["score"],
                "threshold": THRESHOLD,
                "breakdown": result["breakdown"],
                "suggestions": result["suggestions"],
            },
        )

    contact = payload.document.get("contact") or {}
    name = contact.get("name") or user.name or "Resume"

    if fmt == "pdf":
        body = render_pdf(payload.document, payload.template)
    elif fmt == "docx":
        body = render_docx(payload.document, payload.template)
    else:
        body = render_txt(payload.document)

    user.exports_used += 1
    db.add(AccessEvent(user_id=user.id, ip_hash=user.last_ip_hash or "", action=f"export.{fmt}"))
    db.commit()

    filename = export_filename(name, company or "Company", fmt)
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(content=body, media_type=MEDIA[fmt], headers=headers)


@router.post("/cover-letter/txt")
def cover_letter_download(payload: dict, user: User = Depends(get_current_user)):
    text = str(payload.get("text", ""))
    if not text.strip():
        raise HTTPException(status_code=400, detail="Nothing to download")
    name = str(payload.get("name", "") or "Cover_Letter")
    company = str(payload.get("company", "") or "Company")
    filename = export_filename(name, company, "txt").replace("Resume", "Cover_Letter")
    return Response(
        content=text.encode("utf-8"),
        media_type=MEDIA["txt"],
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
