from __future__ import annotations

from typing import Any

from pydantic import BaseModel, EmailStr, Field, field_validator


class EducationItem(BaseModel):
    institution: str = Field(..., min_length=1)
    degree: str = ""
    field: str = ""
    start_year: str | int | None = None
    end_year: str | int | None = None
    details: str = ""


class ExperienceItem(BaseModel):
    company: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    start_date: str = ""
    end_date: str = ""
    location: str = ""
    bullets: list[str] = Field(default_factory=list)


class Certification(BaseModel):
    name: str = Field(..., min_length=1)
    issuer: str = ""
    year: str | int | None = None


class UserProfile(BaseModel):
    name: str = Field(..., min_length=1)
    email: EmailStr
    phone: str = ""
    location: str = ""
    education: list[EducationItem] = Field(default_factory=list)
    experience: list[ExperienceItem] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)
    linkedin: str = ""
    website: str = ""


class ProfileRequest(BaseModel):
    session_id: str = Field(..., min_length=4, description="Client-generated session id")
    profile: UserProfile


class ProfileResponse(BaseModel):
    session_id: str
    message: str = "Profile saved"


class JobAnalysisRequest(BaseModel):
    url: str = Field(..., min_length=8)

    @field_validator("url")
    @classmethod
    def must_be_http(cls, v: str) -> str:
        lowered = v.strip().lower()
        if not (lowered.startswith("http://") or lowered.startswith("https://")):
            raise ValueError("URL must start with http:// or https://")
        return v.strip()


class JobAnalysisResponse(BaseModel):
    job_title: str = ""
    required_skills: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    raw_excerpt: str = ""
    source_url: str = ""


class TailoredExperienceItem(BaseModel):
    company: str
    title: str
    start_date: str = ""
    end_date: str = ""
    location: str = ""
    bullets: list[str] = Field(default_factory=list)


class GeneratedCV(BaseModel):
    professional_summary: str = ""
    skills_highlighted: list[str] = Field(default_factory=list)
    experience: list[TailoredExperienceItem] = Field(default_factory=list)
    education: list[dict[str, Any]] = Field(default_factory=list)
    certifications: list[dict[str, Any]] = Field(default_factory=list)
    contact: dict[str, str] = Field(default_factory=dict)


class KeywordMatchScore(BaseModel):
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    score_percent: float = 0.0


class GenerateCVRequest(BaseModel):
    session_id: str = Field(..., min_length=4)
    profile: UserProfile
    job_analysis: JobAnalysisResponse


class GenerateCVResponse(BaseModel):
    session_id: str
    cv: GeneratedCV
    keyword_match: KeywordMatchScore


class MessageResponse(BaseModel):
    message: str


class SessionRestoreRequest(BaseModel):
    """Rehydrate server memory from a saved client workspace (no OpenAI call)."""

    session_id: str = Field(..., min_length=4)
    profile: UserProfile | None = None
    job_analysis: JobAnalysisResponse | None = None
    cv: GeneratedCV | None = None
    keyword_match: KeywordMatchScore | None = None
    job_title: str = ""


class CVVersionEntry(BaseModel):
    version_id: str
    created_at: str
    label: str = ""
    cv: GeneratedCV
    job_title: str = ""


class WorkspaceByEmailResponse(BaseModel):
    """Snapshot for a workspace matched by profile email (backend DB)."""

    found: bool
    session_id: str | None = None
    profile: UserProfile | None = None
    job_analysis: JobAnalysisResponse | None = None
    cv: GeneratedCV | None = None
    keyword_match: KeywordMatchScore | None = None
