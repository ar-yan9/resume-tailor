"""Request and response models."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")

Template = Literal["classic", "compact", "modern"]


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=200)
    name: str = Field(default="", max_length=120)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class UserOut(BaseModel):
    id: int
    email: str
    name: str
    role: str


class Link(BaseModel):
    label: str = ""
    url: str = ""

    @field_validator("url")
    @classmethod
    def clean_url(cls, value: str) -> str:
        return value.strip()


class Contact(BaseModel):
    name: str = ""
    headline: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    links: list[Link] = Field(default_factory=list)

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str) -> str:
        value = (value or "").strip()
        if value and not EMAIL_RE.match(value):
            raise ValueError("Enter a valid email address, or leave it blank")
        return value


class ExperienceItem(BaseModel):
    title: str = ""
    org: str = ""
    location: str = ""
    start: str = ""
    end: str = ""
    bullets: list[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    name: str = ""
    link: str = ""
    stack: list[str] = Field(default_factory=list)
    bullets: list[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    degree: str = ""
    org: str = ""
    start: str = ""
    end: str = ""
    details: str = ""


class CertificationItem(BaseModel):
    title: str = ""
    issuer: str = ""
    date: str = ""
    credential_id: str = ""
    url: str = ""


class ProfileData(BaseModel):
    contact: Contact = Field(default_factory=Contact)
    summary: str = ""
    skills: list[str] = Field(default_factory=list)
    experience: list[ExperienceItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    certifications: list[CertificationItem] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)


class ProfileOut(BaseModel):
    data: ProfileData
    updated_at: str | None = None


class ApplicationIn(BaseModel):
    company: str = Field(default="", max_length=160)
    role_title: str = Field(default="", max_length=160)
    jd_text: str = Field(default="", max_length=40000)


class ApplicationOut(BaseModel):
    id: int
    company: str
    role_title: str
    jd_text: str
    analysis: dict
    created_at: str
    updated_at: str


class BuildRequest(BaseModel):
    application_id: int | None = None
    template: Template = "classic"
    # Optional per-build overrides, so a user can drop a section for one
    # application without editing their profile.
    include: list[str] = Field(
        default_factory=lambda: ["summary", "skills", "experience", "projects", "education", "certifications"]
    )
    summary_override: str | None = None


class ScoreItem(BaseModel):
    key: str
    label: str
    score: float
    max_score: float
    detail: str


class BuildOut(BaseModel):
    document: dict
    score: int
    threshold: int
    breakdown: list[ScoreItem]
    missing_keywords: list[str]
    suggestions: list[str]


class VersionIn(BaseModel):
    application_id: int | None = None
    label: str = Field(default="", max_length=160)
    template: Template = "classic"
    document: dict
    score: int = 0
    breakdown: dict = Field(default_factory=dict)


class VersionOut(BaseModel):
    id: int
    application_id: int | None
    label: str
    template: str
    score: int
    created_at: str


class VersionDetail(VersionOut):
    document: dict
    breakdown: dict


class ImportTextOut(BaseModel):
    kind: str
    draft: dict
    warnings: list[str] = Field(default_factory=list)


class CertificateDraft(BaseModel):
    title: str = ""
    issuer: str = ""
    date: str = ""
    credential_id: str = ""
    url: str = ""
    confidence: str = "low"
    warnings: list[str] = Field(default_factory=list)


class ProjectDraft(BaseModel):
    name: str = ""
    description: str = ""
    link: str = ""
    stack: list[str] = Field(default_factory=list)
    bullets: list[str] = Field(default_factory=list)
    stars: int = 0
    warnings: list[str] = Field(default_factory=list)


class AdminUserRow(BaseModel):
    id: int
    email: str
    name: str
    created_at: str
    last_login_at: str | None
    login_count: int
    last_ip_hash: str | None
    applications: int
    versions: int


class AdminOverview(BaseModel):
    users: list[AdminUserRow]
    totals: dict
    recent: list[dict]
