from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from skillbridge_ai.core.database import get_db
from skillbridge_ai.models.job import JobDescription
from skillbridge_ai.schemas.job import JobCreate, JobResponse

router = APIRouter(prefix="/jobs", tags=["Job Descriptions"])

TECH_KEYWORDS = [
    "python",
    "fastapi",
    "django",
    "postgresql",
    "docker",
    "redis",
    "git",
    "linux",
    "sql",
    "rest api",
    "aws",
    "rag",
    "llm",
]


def extract_basic_skills(text: str) -> list[str]:
    lowered = text.lower()
    return [kw for kw in TECH_KEYWORDS if kw in lowered]


@router.post("/", response_model=JobResponse)
def create_job(payload: JobCreate, db: Session = Depends(get_db)):  # noqa: B008
    skills = extract_basic_skills(payload.raw_content)
    job = JobDescription(
        title=payload.title,
        company=payload.company,
        raw_content=payload.raw_content,
        extracted_skills=skills,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.get("/", response_model=list[JobResponse])
def list_jobs(db: Session = Depends(get_db)):  # noqa: B008
    return db.query(JobDescription).order_by(JobDescription.id.desc()).all()
