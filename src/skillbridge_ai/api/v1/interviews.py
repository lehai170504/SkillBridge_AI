from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from skillbridge_ai.api.deps import get_current_user
from skillbridge_ai.core.database import get_db
from skillbridge_ai.models.user import User
from skillbridge_ai.schemas.interview import InterviewAnswerRequest, InterviewSessionResponse
from skillbridge_ai.services.interview_service import InterviewService

router = APIRouter(prefix="/interviews", tags=["AI Technical Interviewer"])


@router.post(
    "/jobs/{job_id}/start",
    response_model=InterviewSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_interview_session(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return InterviewService.start_interview(db=db, user=current_user, job_id=job_id)


@router.post("/{session_id}/answer", response_model=InterviewSessionResponse)
def submit_interview_answer(
    session_id: int,
    payload: InterviewAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return InterviewService.submit_answer(
        db=db, user=current_user, session_id=session_id, payload=payload
    )


@router.get("/{session_id}", response_model=InterviewSessionResponse)
def get_interview_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return InterviewService.get_session(db=db, user=current_user, session_id=session_id)


@router.get("/jobs/{job_id}", response_model=list[InterviewSessionResponse])
def list_job_interviews(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return InterviewService.list_job_sessions(db=db, user=current_user, job_id=job_id)
