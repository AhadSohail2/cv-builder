"""Engine, session factory, and FastAPI dependency for PostgreSQL (SQLAlchemy 2)."""

from __future__ import annotations

import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


def database_url() -> str:
    """Connection URL from env (must match docker-compose host port + credentials)."""
    explicit = os.environ.get("DATABASE_URL")
    if explicit:
        return explicit
    port = os.environ.get("CV_BUILDER_PG_PORT", "5435")
    return f"postgresql+psycopg://cvbuilder:cvbuilder@127.0.0.1:{port}/cvbuilder"


class Base(DeclarativeBase):
    pass


_engine = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine():
    """Lazy engine so `.env` is loaded before the first connection."""
    global _engine, _SessionLocal
    if _engine is None:
        _engine = create_engine(
            database_url(),
            pool_pre_ping=True,
            echo=bool(os.environ.get("SQL_ECHO", "")),
        )
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine)
    return _engine


def get_db() -> Generator[Session, None, None]:
    get_engine()
    assert _SessionLocal is not None
    db = _SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db() -> None:
    from backend.db import models  # noqa: F401 — register metadata

    Base.metadata.create_all(bind=get_engine())
