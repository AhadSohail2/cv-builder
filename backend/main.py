"""
FastAPI entrypoint for the AI CV generator.
Run from project root: uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

# Ensure project root is importable (utils, backend)
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

try:
    from dotenv import load_dotenv

    load_dotenv(_ROOT / ".env")
except ImportError:
    pass

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from backend.db.database import database_url, get_db, init_db
from backend.routes import cv, job, profile, session, workspace

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        init_db()
    except OperationalError as e:
        logger.exception("PostgreSQL connection failed")
        du = database_url()
        tail = du.split("@", 1)[-1] if "@" in du else du
        msg = (
            "Cannot connect to PostgreSQL.\n"
            "  1. Start the DB: ./scripts/docker-postgres.sh\n"
            "  2. If you see 'password authentication failed', reset the Docker volume "
            "(dev only): ./scripts/docker-postgres.sh --reset\n"
            f"  3. Ensure DATABASE_URL matches compose credentials (connecting to …@{tail})\n"
        )
        raise RuntimeError(msg) from e
    yield


app = FastAPI(
    title="AI CV Generator API",
    description="Profile storage, job scraping, AI tailoring, and PDF export.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(profile.router)
app.include_router(job.router)
app.include_router(cv.router)
app.include_router(session.router)
app.include_router(workspace.router)


@app.get("/health")
def health(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "postgresql"}


@app.get("/")
async def root() -> dict[str, str]:
    return {"service": "AI CV Generator API", "docs": "/docs"}
