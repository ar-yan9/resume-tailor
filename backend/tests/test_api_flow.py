"""End to end through the API: profile, job, build, gate, export, versions."""

import io

import pytest
from docx import Document as DocxDocument
from reportlab.pdfgen import canvas


@pytest.fixture(autouse=True)
def free_run(monkeypatch):
    """These tests exercise the resume flow, not the star gate, so the gate is
    switched off here and tested on its own in test_star_gate.py."""
    import app.routers.build as build_router
    import app.routers.exports as export_router

    monkeypatch.setattr(build_router, "requires_gate", lambda user: False)
    monkeypatch.setattr(export_router, "requires_gate", lambda user: False)


def _save_profile(client, profile):
    response = client.put("/api/profile", json=profile)
    assert response.status_code == 200, response.text
    return response.json()


def _make_application(client, strong_jd):
    response = client.post(
        "/api/applications", json={"company": "Acme Systems", "role_title": "Backend Intern", "jd_text": strong_jd}
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_profile_round_trip(user_client, full_profile):
    saved = _save_profile(user_client, full_profile)
    assert saved["data"]["contact"]["name"] == "Aryan Kumar"
    fetched = user_client.get("/api/profile").json()
    assert fetched["data"]["skills"] == full_profile["skills"]


def test_profile_rejects_bad_email(user_client, full_profile):
    broken = {**full_profile, "contact": {**full_profile["contact"], "email": "not-an-email"}}
    response = user_client.put("/api/profile", json=broken)
    assert response.status_code == 422


def test_analyse_returns_gaps(user_client, full_profile):
    _save_profile(user_client, full_profile)
    response = user_client.post(
        "/api/applications/analyse",
        json={"company": "", "role_title": "", "jd_text": "Requirements:\n- Python\n- Kubernetes\n"},
    )
    assert response.status_code == 200
    gaps = response.json()["gaps"]
    assert "Kubernetes" in gaps["missing_must"]
    assert "Python" in gaps["covered_must"]


def test_build_scores_and_export_gate(user_client, full_profile, strong_jd):
    _save_profile(user_client, full_profile)
    application = _make_application(user_client, strong_jd)

    build = user_client.post("/api/build", json={"application_id": application["id"], "template": "classic"})
    assert build.status_code == 200, build.text
    payload = build.json()
    assert payload["score"] >= payload["threshold"]
    assert len(payload["breakdown"]) == 10

    pdf = user_client.post(
        "/api/export/pdf",
        json={"document": payload["document"], "application_id": application["id"], "template": "classic"},
    )
    assert pdf.status_code == 200
    assert pdf.content[:4] == b"%PDF"
    assert "attachment" in pdf.headers["content-disposition"]
    assert pdf.headers["content-disposition"].endswith('.pdf"')


def test_export_is_blocked_below_threshold(user_client, full_profile, strong_jd):
    _save_profile(user_client, full_profile)
    application = _make_application(user_client, strong_jd)
    build = user_client.post("/api/build", json={"application_id": application["id"]}).json()

    thin = {**build["document"], "skills": ["Python"], "experience": [], "projects": [], "certifications": []}
    response = user_client.post(
        "/api/export/pdf",
        json={"document": thin, "application_id": application["id"], "template": "classic"},
    )
    assert response.status_code == 409
    detail = response.json()["detail"]
    assert detail["score"] < detail["threshold"]
    assert detail["suggestions"]


def test_docx_and_txt_exports(user_client, full_profile, strong_jd):
    _save_profile(user_client, full_profile)
    application = _make_application(user_client, strong_jd)
    document = user_client.post("/api/build", json={"application_id": application["id"]}).json()["document"]

    docx = user_client.post("/api/export/docx", json={"document": document, "application_id": application["id"]})
    assert docx.status_code == 200
    assert docx.content[:2] == b"PK"
    parsed = DocxDocument(io.BytesIO(docx.content))
    text = "\n".join(p.text for p in parsed.paragraphs)
    assert "Aryan Kumar" in text
    assert "SKILLS" in text

    txt = user_client.post("/api/export/txt", json={"document": document, "application_id": application["id"]})
    assert txt.status_code == 200
    assert b"EXPERIENCE" in txt.content


def test_versions_are_saved_and_isolated(client, full_profile, strong_jd):
    email_a = "owner-a@example.com"
    email_b = "owner-b@example.com"
    client.post("/api/auth/signup", json={"email": email_a, "password": "long-enough-1"})
    _save_profile(client, full_profile)
    application = _make_application(client, strong_jd)
    build = client.post("/api/build", json={"application_id": application["id"]}).json()
    version = client.post(
        "/api/versions",
        json={
            "application_id": application["id"],
            "label": "Acme Systems - Backend Intern",
            "template": "classic",
            "document": build["document"],
            "score": build["score"],
            "breakdown": {"score": build["score"]},
        },
    )
    assert version.status_code == 201, version.text
    version_id = version.json()["id"]

    detail = client.get(f"/api/versions/{version_id}")
    assert detail.status_code == 200
    assert detail.json()["score"] >= 95

    client.post("/api/auth/logout")
    client.post("/api/auth/signup", json={"email": email_b, "password": "long-enough-1"})
    assert client.get(f"/api/versions/{version_id}").status_code == 404
    assert client.get("/api/versions").json() == []


def test_cover_letter_uses_saved_facts(user_client, full_profile, strong_jd):
    _save_profile(user_client, full_profile)
    application = _make_application(user_client, strong_jd)
    response = user_client.post("/api/build/cover-letter", json={"application_id": application["id"]})
    assert response.status_code == 200
    text = response.json()["text"]
    assert "Aryan Kumar" in text
    assert "Acme Systems" in text
    assert "Dear Hiring Manager" in text


def test_bullet_suggestions_endpoint(user_client):
    response = user_client.post("/api/build/bullets", json={"bullets": ["Responsible for tests"]})
    assert response.status_code == 200
    suggestion = response.json()["suggestions"][0]
    assert suggestion["suggestion"].startswith("Owned")


def test_import_certificate_pdf(user_client):
    from tests.test_text_extract import make_pdf

    data = make_pdf(
        [
            "Coursera",
            "Certificate of Completion",
            "Google IT Automation with Python",
            "This certifies that Aryan Kumar has successfully completed the course",
            "Issued: 12 March 2026",
            "Credential ID: 8FJ2K9QW7L",
            "Verify at https://coursera.org/verify/8FJ2K9QW7L",
        ]
    )
    response = user_client.post(
        "/api/import/certificate", files={"file": ("cert.pdf", data, "application/pdf")}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["issuer"] == "Coursera"
    assert body["credential_id"] == "8FJ2K9QW7L"


def test_import_resume_pdf(user_client):
    from tests.test_text_extract import make_pdf

    data = make_pdf(
        [
            "Aryan Kumar",
            "aryan@example.com | +91 63604 91151",
            "SKILLS",
            "Python, FastAPI, Docker",
            "EXPERIENCE",
            "Backend Intern - Acme Systems",
            "Jan 2025 - Mar 2025",
            "- Built 12 REST endpoints in FastAPI",
        ]
    )
    response = user_client.post("/api/import/resume", files={"file": ("cv.pdf", data, "application/pdf")})
    assert response.status_code == 200, response.text
    draft = response.json()["draft"]
    assert "Python" in draft["skills"]
    assert draft["experience"][0]["title"] == "Backend Intern"


def test_unauthenticated_requests_are_rejected(client):
    client.post("/api/auth/logout")
    assert client.get("/api/profile").status_code == 401
    assert client.post("/api/build", json={}).status_code == 401
