from fastapi import APIRouter, Body, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.models.schemas import CVVersionEntry, GenerateCVRequest, GenerateCVResponse, GeneratedCV
from backend.services import workspace_repository as repo
from utils.ai_generator import compute_keyword_match, cv_to_searchable_text, generate_tailored_cv
from utils.pdf_generator import build_cv_pdf, build_cv_pdf_html, cv_to_markdown

router = APIRouter(tags=["cv"])


@router.post("/generate-cv", response_model=GenerateCVResponse)
async def generate_cv(body: GenerateCVRequest, db: Session = Depends(get_db)) -> GenerateCVResponse:
    try:
        cv, match = await generate_tailored_cv(body.profile, body.job_analysis)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CV generation failed: {e!s}") from e

    repo.save_profile(db, body.session_id, body.profile)
    repo.save_job_analysis(db, body.session_id, body.job_analysis)
    repo.save_generated(
        db,
        body.session_id,
        cv,
        match,
        job_title=body.job_analysis.job_title,
    )
    return GenerateCVResponse(session_id=body.session_id, cv=cv, keyword_match=match)


_PDF_FORMATS = frozenset({"reportlab", "chronological", "functional"})


@router.get("/export-pdf")
async def export_pdf(
    session_id: str = Query(..., min_length=4),
    pdf_format: str = Query(
        "reportlab",
        alias="format",
        description="reportlab (default) | chronological (HTML) | functional (HTML)",
    ),
    db: Session = Depends(get_db),
) -> Response:
    if pdf_format not in _PDF_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid format. Use one of: {', '.join(sorted(_PDF_FORMATS))}.",
        )
    cv = repo.get_generated(db, session_id)
    if not cv:
        raise HTTPException(status_code=404, detail="No generated CV for this session. Run POST /generate-cv first.")
    try:
        if pdf_format == "reportlab":
            pdf_bytes = build_cv_pdf(cv)
            fname = f"cv-{session_id[:8]}.pdf"
        elif pdf_format == "chronological":
            pdf_bytes = build_cv_pdf_html(cv, "chronological")
            fname = f"cv-chronological-{session_id[:8]}.pdf"
        else:
            pdf_bytes = build_cv_pdf_html(cv, "functional")
            fname = f"cv-functional-{session_id[:8]}.pdf"
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF build failed: {e!s}") from e
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


@router.get("/export-markdown")
async def export_markdown(session_id: str = Query(..., min_length=4), db: Session = Depends(get_db)) -> Response:
    cv = repo.get_generated(db, session_id)
    if not cv:
        raise HTTPException(status_code=404, detail="No generated CV for this session.")
    md = cv_to_markdown(cv)
    return Response(
        content=md.encode("utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="cv-{session_id[:8]}.md"'},
    )


@router.get("/cv-versions", response_model=list[CVVersionEntry])
async def list_cv_versions(session_id: str = Query(..., min_length=4), db: Session = Depends(get_db)) -> list[CVVersionEntry]:
    return repo.list_versions(db, session_id)


@router.post("/save-cv-edit", response_model=GenerateCVResponse)
async def save_edited_cv(
    session_id: str = Query(..., min_length=4),
    cv: GeneratedCV = Body(...),
    db: Session = Depends(get_db),
) -> GenerateCVResponse:
    """Persist an edited CV from the frontend preview."""
    profile = repo.get_profile(db, session_id)
    job = repo.get_job_analysis(db, session_id)
    if not profile or not job:
        raise HTTPException(
            status_code=400,
            detail="Missing stored profile or job analysis for this session.",
        )
    match = compute_keyword_match(cv_to_searchable_text(cv), job.keywords)

    repo.save_generated(db, session_id, cv, match, job_title=job.job_title)
    return GenerateCVResponse(session_id=session_id, cv=cv, keyword_match=match)

