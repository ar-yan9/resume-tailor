"""Import a resume, a certificate or a GitHub repository.

Nothing imported here is saved to the profile. Each endpoint returns a draft
that the user reviews and edits; saving happens through the normal profile
save, with the user's own confirmation.
"""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from ..config import get_settings
from ..deps import get_current_user
from ..models import User
from ..schemas import CertificateDraft, ProjectDraft
from ..services.certificate_parse import parse_certificate_text
from ..services.ocr import image_text
from ..services.github_import import GitHubImportError, import_repo
from ..services.resume_parse import parse_resume
from ..services.text_extract import ExtractionError, extract_text

router = APIRouter(prefix="/api/import", tags=["import"])

MAX_BYTES = get_settings().max_upload_mb * 1024 * 1024


async def _read(upload: UploadFile) -> bytes:
    data = await upload.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="That file is too large")
    if not data:
        raise HTTPException(status_code=400, detail="That file is empty")
    return data


@router.post("/resume")
async def import_resume(file: UploadFile = File(...), user: User = Depends(get_current_user)):
    data = await _read(file)
    try:
        text = extract_text(file.filename or "", data)
    except ExtractionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    parsed = parse_resume(text)
    return {"kind": "resume", "draft": parsed["draft"], "warnings": parsed["warnings"], "text": text[:20000]}


@router.post("/certificate", response_model=CertificateDraft)
async def import_certificate(file: UploadFile = File(...), user: User = Depends(get_current_user)):
    data = await _read(file)
    name = (file.filename or "").lower()
    is_image = name.endswith((".png", ".jpg", ".jpeg", ".webp", ".heic", ".bmp", ".tif", ".tiff"))

    if is_image:
        try:
            text = image_text(data)
        except ExtractionError as exc:
            # Nothing usable was read. Return an empty draft with the reason, so
            # the user fills the four fields rather than trusting a guess.
            return CertificateDraft(confidence="low", warnings=[str(exc)])
        parsed = parse_certificate_text(text)
        parsed["confidence"] = {"high": "medium", "medium": "low"}.get(parsed["confidence"], "low")
        parsed["warnings"] = [
            "These fields were read from an image with OCR, so check each one against the certificate."
        ] + parsed["warnings"]
        return CertificateDraft(**parsed)

    try:
        text = extract_text(file.filename or "", data)
    except ExtractionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return CertificateDraft(**parse_certificate_text(text))


@router.post("/project", response_model=ProjectDraft)
def import_project(payload: dict, user: User = Depends(get_current_user)):
    reference = str(payload.get("reference", "")).strip()
    if not reference:
        raise HTTPException(status_code=400, detail="Paste a repository link")
    try:
        draft = import_repo(reference)
    except GitHubImportError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return ProjectDraft(**draft)
