from fastapi import APIRouter, Body, Depends, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from skillbridge_ai.api.deps import get_current_user
from skillbridge_ai.core.database import get_db
from skillbridge_ai.models.analysis import AnalysisReport
from skillbridge_ai.models.user import User
from skillbridge_ai.schemas.analysis import AnalysisReportResponse, TailoredCVResponse
from skillbridge_ai.services.analysis_service import AnalysisService

router = APIRouter(prefix="/analyses", tags=["Skill Gap Analysis"])


@router.post(
    "/jobs/{job_id}", 
    response_model=AnalysisReportResponse, 
    status_code=status.HTTP_201_CREATED)
def analyze_job_against_cv(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return AnalysisService.run_gap_analysis(db=db, user=current_user, job_id=job_id)


@router.post("/jobs/{job_id}/stream")
def stream_analyze_job_against_cv(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job, cv_combined, llm_cv_context = AnalysisService.prepare_gap_analysis_context(
        db=db, user=current_user, job_id=job_id
    )
    return StreamingResponse(
        AnalysisService.stream_gap_analysis_events(
            db=db,
            user=current_user,
            job=job,
            cv_combined=cv_combined,
            llm_cv_context=llm_cv_context,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/jobs/{job_id}/tailor-cv", response_model=TailoredCVResponse)
def tailor_cv_for_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return AnalysisService.tailor_cv_for_job(db=db, user=current_user, job_id=job_id)


@router.post("/jobs/{job_id}/export-docx")
def export_tailored_cv_docx(
    job_id: int,
    payload: TailoredCVResponse | None = Body(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job, _, _ = AnalysisService.prepare_gap_analysis_context(
        db=db, user=current_user, job_id=job_id
    )
    tailored = payload or AnalysisService.tailor_cv_for_job(
        db=db, user=current_user, job_id=job_id
    )
    docx_stream = AnalysisService.build_tailored_cv_docx(
        user=current_user, job=job, tailored=tailored
    )
    return StreamingResponse(
        docx_stream,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f'attachment; filename="tailored-cv-job-{job_id}.docx"'
        },
    )


@router.get("/jobs/{job_id}", response_model=list[AnalysisReportResponse])
def list_analyses_for_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(AnalysisReport)
        .filter(
            AnalysisReport.job_id == job_id,
            AnalysisReport.user_id == current_user.id,
        )
        .order_by(AnalysisReport.id.desc())
        .all()
    )


@router.get("/", response_model=list[AnalysisReportResponse])
def list_my_analyses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(AnalysisReport)
        .filter(AnalysisReport.user_id == current_user.id)
        .order_by(AnalysisReport.id.desc())
        .all()
    )