"""Test fixtures. A temporary SQLite file keeps tests independent."""

from __future__ import annotations

import os
import tempfile

TEST_DB = os.path.join(tempfile.mkdtemp(prefix="resume-tailor-tests-"), "test.db")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{TEST_DB}")
os.environ.setdefault("SECRET_KEY", "test-secret-key-0123456789abcdef0123456789abcdef")
os.environ.setdefault("IP_HASH_SECRET", "test-ip-salt")
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("ADMIN_EMAIL", "owner@example.com")
os.environ.setdefault("ADMIN_PASSWORD", "owner-password-123")

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def user_client(client):
    """A signed-in ordinary user."""
    email = f"user{os.urandom(4).hex()}@example.com"
    response = client.post(
        "/api/auth/signup",
        json={"email": email, "password": "correct-horse-1", "name": "Test User"},
    )
    assert response.status_code == 201, response.text
    return client


@pytest.fixture
def admin_client(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "owner@example.com", "password": "owner-password-123"},
    )
    assert response.status_code == 200, response.text
    return client


@pytest.fixture
def full_profile():
    return {
        "contact": {
            "name": "Aryan Kumar",
            "headline": "Backend and Security Developer",
            "email": "aryan@example.com",
            "phone": "+91 63604 91151",
            "location": "Bengaluru, India",
            "links": [
                {"label": "GitHub", "url": "https://github.com/ar-yan9"},
                {"label": "Portfolio", "url": "https://ar-yan9.github.io"},
            ],
        },
        "summary": (
            "Backend developer working in Python and FastAPI, with hands-on security work: "
            "authentication, log analysis and vulnerability scanning. Ships tested code with "
            "CI on every push."
        ),
        "skills": [
            "Python", "FastAPI", "SQL", "MySQL", "PostgreSQL", "Docker", "Git",
            "GitHub Actions", "CI/CD", "REST APIs", "React", "TypeScript", "pytest",
            "Linux", "JWT", "OAuth", "Redis", "SQLAlchemy",
        ],
        "experience": [
            {
                "title": "Cyber Security Intern",
                "org": "SkillCraft Technologies",
                "location": "Remote",
                "start": "Jul 2025",
                "end": "Aug 2025",
                "bullets": [
                    "Triaged 120 authentication alerts a week and cut false positives by 35%.",
                    "Documented 14 incident playbooks that the team reused in 3 later reviews.",
                    "Automated log parsing in Python, saving about 6 hours of manual review each week.",
                    "Reviewed 30 access-control requests and flagged 4 that broke least-privilege rules.",
                ],
            }
        ],
        "projects": [
            {
                "name": "Resume Tailor",
                "link": "https://github.com/ar-yan9/resume-tailor",
                "stack": ["FastAPI", "React", "PostgreSQL", "Docker"],
                "bullets": [
                    "Built a FastAPI and React app that scores a resume against a published 10-point rubric.",
                    "Wrote 40 backend tests covering parsing, scoring and the export gate.",
                    "Deployed with Docker on a free tier, holding cold starts under 40 seconds.",
                    "Stored 6 tables in PostgreSQL with SQLAlchemy, keeping every query under 40 ms.",
                    "Added JWT sessions with Argon2 hashing so a user returns to saved work.",
                ],
            },
            {
                "name": "Session Gate",
                "link": "https://github.com/ar-yan9/session-gate",
                "stack": ["FastAPI", "SQLite", "Argon2"],
                "bullets": [
                    "Implemented Argon2id hashing and server-side sessions for 8 concurrent devices.",
                    "Hardened 26 tests across Windows and Ubuntu CI runners.",
                ],
            },
        ],
        "education": [
            {
                "degree": "MCA, Computer Applications",
                "org": "Amity University",
                "start": "2025",
                "end": "2027",
                "details": "CGPA 8.16",
            }
        ],
        "certifications": [
            {
                "title": "Cybersecurity Analyst Job Simulation",
                "issuer": "Tata (Forage)",
                "date": "Jun 2025",
                "credential_id": "TCS-88213",
                "url": "https://forage.com/verify/TCS-88213",
            }
        ],
        "languages": ["English", "Hindi"],
    }


@pytest.fixture
def strong_jd():
    return """
    Backend Developer Intern
    Company: Acme Systems

    Requirements:
    - Strong Python and FastAPI experience
    - Working knowledge of SQL and PostgreSQL
    - Familiar with Docker and CI/CD pipelines
    - Experience writing tests with pytest
    - Understanding of REST APIs and authentication with JWT

    Nice to have:
    - Exposure to Redis
    - React or TypeScript
    """
