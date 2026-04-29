"""Persistence for workspace state using PostgreSQL via SQLAlchemy."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.db.models import CVVersion, WorkspaceSession
from backend.models.schemas import (
    CVVersionEntry,
    GeneratedCV,
    JobAnalysisResponse,
    KeywordMatchScore,
    UserProfile,
)


def find_workspace_by_email(db: Session, email: str) -> WorkspaceSession | None:
    """Most recently updated row whose saved profile email matches (case-insensitive)."""
    e = email.strip().lower()
    if not e:
        return None
    email_txt = WorkspaceSession.profile_json["email"].astext
    stmt = (
        select(WorkspaceSession)
        .where(WorkspaceSession.profile_json.isnot(None))
        .where(func.lower(email_txt) == e)
        .order_by(WorkspaceSession.updated_at.desc())
        .limit(1)
    )
    return db.scalar(stmt)


def get_or_create_workspace(db: Session, session_id: str) -> WorkspaceSession:
    row = db.scalar(select(WorkspaceSession).where(WorkspaceSession.session_id == session_id))
    if row:
        return row
    row = WorkspaceSession(session_id=session_id)
    db.add(row)
    db.flush()
    return row


def save_profile(db: Session, session_id: str, profile: UserProfile) -> None:
    ws = get_or_create_workspace(db, session_id)
    ws.profile_json = profile.model_dump(mode="json")


def get_profile(db: Session, session_id: str) -> UserProfile | None:
    ws = db.scalar(select(WorkspaceSession).where(WorkspaceSession.session_id == session_id))
    if not ws or not ws.profile_json:
        return None
    return UserProfile.model_validate(ws.profile_json)


def save_job_analysis(db: Session, session_id: str, job: JobAnalysisResponse) -> None:
    ws = get_or_create_workspace(db, session_id)
    ws.job_analysis_json = job.model_dump(mode="json")


def get_job_analysis(db: Session, session_id: str) -> JobAnalysisResponse | None:
    ws = db.scalar(select(WorkspaceSession).where(WorkspaceSession.session_id == session_id))
    if not ws or not ws.job_analysis_json:
        return None
    return JobAnalysisResponse.model_validate(ws.job_analysis_json)


def save_generated(
    db: Session,
    session_id: str,
    cv: GeneratedCV,
    match: KeywordMatchScore,
    job_title: str = "",
) -> CVVersionEntry:
    ws = get_or_create_workspace(db, session_id)
    ws.generated_cv_json = cv.model_dump(mode="json")
    ws.keyword_match_json = match.model_dump(mode="json")

    vid = str(uuid.uuid4())
    ver = CVVersion(
        session_id=session_id,
        version_uuid=vid,
        created_at=datetime.now(timezone.utc),
        job_title=job_title or "",
        cv_json=cv.model_dump(mode="json"),
    )
    db.add(ver)
    db.flush()
    return CVVersionEntry(
        version_id=vid,
        created_at=ver.created_at.isoformat(),
        label="",
        cv=cv,
        job_title=job_title,
    )


def get_generated(db: Session, session_id: str) -> GeneratedCV | None:
    ws = db.scalar(select(WorkspaceSession).where(WorkspaceSession.session_id == session_id))
    if not ws or not ws.generated_cv_json:
        return None
    return GeneratedCV.model_validate(ws.generated_cv_json)


def list_versions(db: Session, session_id: str) -> list[CVVersionEntry]:
    rows = db.scalars(
        select(CVVersion)
        .where(CVVersion.session_id == session_id)
        .order_by(CVVersion.id.asc())
    ).all()
    out: list[CVVersionEntry] = []
    for r in rows:
        out.append(
            CVVersionEntry(
                version_id=r.version_uuid,
                created_at=r.created_at.isoformat(),
                label="",
                cv=GeneratedCV.model_validate(r.cv_json),
                job_title=r.job_title,
            )
        )
    return out


def restore_session_data(
    db: Session,
    session_id: str,
    *,
    profile: UserProfile | None = None,
    job: JobAnalysisResponse | None = None,
    cv: GeneratedCV | None = None,
    match: KeywordMatchScore | None = None,
) -> None:
    ws = get_or_create_workspace(db, session_id)
    if profile is not None:
        ws.profile_json = profile.model_dump(mode="json")
    if job is not None:
        ws.job_analysis_json = job.model_dump(mode="json")
    if cv is not None and match is not None:
        ws.generated_cv_json = cv.model_dump(mode="json")
        ws.keyword_match_json = match.model_dump(mode="json")
