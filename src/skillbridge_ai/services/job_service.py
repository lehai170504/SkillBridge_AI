from sqlalchemy import func
from sqlalchemy.orm import Session

from skillbridge_ai.models.job import JobDescription
from skillbridge_ai.models.user import User
from skillbridge_ai.schemas.job import JobCreate
from skillbridge_ai.services.ai_service import AIService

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
        embedding: list[float] | None = None
        try:
            embed_input = f"{payload.title}\n{payload.company or ''}\n{payload.raw_content}"
            embedding = AIService.embed_text(embed_input)
        except Exception:
            embedding = None

        bind = db.get_bind()
        full_text = f"{payload.title} {payload.company or ''} {payload.raw_content}".strip()
        search_vector = (
            func.to_tsvector("simple", full_text)
            if bind is not None and bind.dialect.name == "postgresql"
            else full_text.lower()
        )

        job = JobDescription(
            user_id=user.id,
            title=payload.title,
            company=payload.company,
            raw_content=payload.raw_content,
            extracted_skills=skills,
            embedding=embedding,
            search_vector=search_vector,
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

    @staticmethod
    def search_similar_jobs(
        db: Session, user: User, query_text: str, limit: int = 5
    ) -> list[JobDescription]:
        try:
            return AIService.find_similar_jobs(
                db=db, user=user, query_text=query_text, limit=limit
            )
        except Exception:
            return (
                db.query(JobDescription)
                .filter(JobDescription.user_id == user.id)
                .order_by(JobDescription.id.desc())
                .limit(limit)
                .all()
            )

    @staticmethod
    def get_job(db: Session, user: User, job_id: int) -> JobDescription | None:
        return (
            db.query(JobDescription)
            .filter(JobDescription.id == job_id, JobDescription.user_id == user.id)
            .first()
        )