from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from skillbridge_ai.api.deps import get_current_user
from skillbridge_ai.core.database import get_db
from skillbridge_ai.models.user import User
from skillbridge_ai.schemas.job import JobCreate, JobResponse
from skillbridge_ai.services.job_service import JobService

router = APIRouter(prefix="/jobs", tags=["Job Descriptions"])


@router.post("/", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return JobService.create_job(db=db, user=current_user, payload=payload)


@router.get("/", response_model=list[JobResponse])
def list_jobs(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return JobService.list_jobs(db=db, user=current_user, skip=skip, limit=limit)