from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.models.schemas import MessageResponse, SessionRestoreRequest
from backend.services import workspace_repository as repo

router = APIRouter(tags=["session"])


@router.post("/session/restore", response_model=MessageResponse)
async def restore_session(body: SessionRestoreRequest, db: Session = Depends(get_db)) -> MessageResponse:
    """Restore profile / job analysis / generated CV into storage (e.g. after Streamlit loads local file)."""
    if body.cv is not None and body.keyword_match is None:
        raise HTTPException(status_code=400, detail="keyword_match is required when cv is provided.")
    if body.cv is None and body.keyword_match is not None:
        raise HTTPException(status_code=400, detail="cv is required when keyword_match is provided.")

    repo.restore_session_data(
        db,
        body.session_id,
        profile=body.profile,
        job=body.job_analysis,
        cv=body.cv,
        match=body.keyword_match,
    )
    return MessageResponse(message="Session restored")
