from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.models.schemas import ProfileRequest, ProfileResponse
from backend.services import workspace_repository as repo

router = APIRouter(tags=["profile"])


@router.post("/profile", response_model=ProfileResponse)
async def save_profile(body: ProfileRequest, db: Session = Depends(get_db)) -> ProfileResponse:
    repo.save_profile(db, body.session_id, body.profile)
    return ProfileResponse(session_id=body.session_id, message="Profile saved")
