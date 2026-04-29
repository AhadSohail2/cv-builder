"""SQLAlchemy ORM models (PostgreSQL)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.db.database import Base


class WorkspaceSession(Base):
    """One row per client session_id; JSON columns hold current Pydantic payloads."""

    __tablename__ = "workspace_sessions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    profile_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    job_analysis_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    generated_cv_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    keyword_match_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    versions: Mapped[list["CVVersion"]] = relationship(
        "CVVersion",
        back_populates="workspace",
        cascade="all, delete-orphan",
    )


class CVVersion(Base):
    __tablename__ = "cv_versions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("workspace_sessions.session_id", ondelete="CASCADE"),
        index=True,
    )
    version_uuid: Mapped[str] = mapped_column(String(40), default=lambda: str(uuid.uuid4()))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )
    job_title: Mapped[str] = mapped_column(String(512), default="")
    cv_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)

    workspace: Mapped["WorkspaceSession"] = relationship("WorkspaceSession", back_populates="versions")
