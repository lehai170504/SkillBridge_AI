from sqlalchemy.orm import Session

from skillbridge_ai.models.job import JobDescription
from skillbridge_ai.models.user import User
from skillbridge_ai.schemas.job import JobCreate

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
    "kubernetes",
    "typescript",
    "next.js",
]


class JobService:
    @staticmethod
    def extract_basic_skills(text: str) -> list[str]:
        lowered = text.lower()
        return [kw for kw in TECH_KEYWORDS if kw in lowered]

    @classmethod
    def create_job(cls, db: Session, user: User, payload: JobCreate) -> JobDescription:
        skills = cls.extract_basic_skills(payload.raw_content)
        job = JobDescription(
            user_id=user.id,
            title=payload.title,
            company=payload.company,
            raw_content=payload.raw_content,
            extracted_skills=skills,
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    @staticmethod
    def list_jobs(
        db: Session, user: User, skip: int = 0, limit: int = 20
    ) -> list[JobDescription]:
        return (
            db.query(JobDescription)
            .filter(JobDescription.user_id == user.id)
            .order_by(JobDescription.id.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )