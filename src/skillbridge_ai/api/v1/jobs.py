from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from skillbridge_ai.core.database import get_db
from skillbridge_ai.schemas.job import JobCreate, JobResponse
from skillbridge_ai.services.job_service import JobService

router = APIRouter(prefix="/jobs", tags=["Job Descriptions"])


@router.post("/", response_model=JobResponse)
def create_job(payload: JobCreate, db: Session = Depends(get_db)):
    return JobService.create_job(db=db, payload=payload)


@router.get("/", response_model=list[JobResponse])
def list_jobs(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return JobService.list_jobs(db=db, skip=skip, limit=limit)