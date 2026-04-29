from fastapi import APIRouter, Depends, Query
from pydantic import EmailStr
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.models.schemas import KeywordMatchScore, WorkspaceByEmailResponse
from backend.services import workspace_repository as repo

router = APIRouter(tags=["workspace"])


@router.get("/workspace/by-email", response_model=WorkspaceByEmailResponse)
def workspace_by_email(
    email: EmailStr = Query(..., description="Email saved on a profile in the database"),
    db: Session = Depends(get_db),
) -> WorkspaceByEmailResponse:
    ws = repo.find_workspace_by_email(db, str(email))
    if not ws:
        return WorkspaceByEmailResponse(found=False)

    profile = repo.get_profile(db, ws.session_id)
    job = repo.get_job_analysis(db, ws.session_id)
    cv = repo.get_generated(db, ws.session_id)
    km: KeywordMatchScore | None = None
    if ws.keyword_match_json:
        km = KeywordMatchScore.model_validate(ws.keyword_match_json)

    return WorkspaceByEmailResponse(
        found=True,
        session_id=ws.session_id,
        profile=profile,
        job_analysis=job,
        cv=cv,
        keyword_match=km,
    )
