from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.models.schemas import JobAnalysisRequest, JobAnalysisResponse
from backend.services import workspace_repository as repo
from utils.scraper import analyze_job_posting

router = APIRouter(tags=["job"])


@router.post("/analyze-job", response_model=JobAnalysisResponse)
async def analyze_job(
    body: JobAnalysisRequest,
    session_id: str | None = Query(None, description="Optional: cache result for this session"),
    db: Session = Depends(get_db),
) -> JobAnalysisResponse:
    try:
        result = await run_in_threadpool(analyze_job_posting, body.url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to fetch or parse job URL: {e!s}",
        ) from e
    if session_id:
        repo.save_job_analysis(db, session_id, result)
    return result
