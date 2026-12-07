from google import genai
from google.genai import types
from sqlalchemy.orm import Session

from skillbridge_ai.core.config import settings
from skillbridge_ai.models.job import JobDescription
from skillbridge_ai.models.user import User
from skillbridge_ai.schemas.analysis import SkillGapAnalysisResult


class AIService:
    @staticmethod
    def _get_client() -> genai.Client | None:
        if not settings.GEMINI_API_KEY:
            return None
        return genai.Client(api_key=settings.GEMINI_API_KEY)

    @classmethod
    def embed_text(cls, text: str) -> list[float] | None:
        client = cls._get_client()
        cleaned = text.strip()
        if not client or not cleaned:
            return None

        response = client.models.embed_content(
            model=settings.GEMINI_EMBEDDING_MODEL,
            contents=cleaned[:4000],
            config=types.EmbedContentConfig(
                output_dimensionality=settings.EMBEDDING_DIM
            ),
        )
        if not response.embeddings or not response.embeddings[0].values:
            return None

        vector = [float(x) for x in response.embeddings[0].values]
        if len(vector) != settings.EMBEDDING_DIM:
            return None
        return vector

    @classmethod
    def generate_gap_analysis_with_llm(
        cls, cv_text: str, job: JobDescription
    ) -> SkillGapAnalysisResult | None:
        client = cls._get_client()
        if not client:
            return None

        prompt = (
            "Bạn là AI Career & Technical Mentor. Hãy đối chiếu CV ứng viên và JD dưới đây, "
            "đánh giá mức độ phù hợp, kỹ năng đã khớp, lỗ hổng kỹ năng và lộ trình "
            "học bù đắp theo tuần."
            "Trả lời tiếng Việt rõ ràng, thực tế, tập trung vào hành động cụ thể.\n\n"
            f"=== CV ===\n{cv_text[:4000]}\n\n"
            f"=== JD ({job.title} - {job.company or 'N/A'}) ===\n{job.raw_content[:4000]}"
        )
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=SkillGapAnalysisResult,
                temperature=0.2,
            ),
        )
        if response.parsed:
            return SkillGapAnalysisResult.model_validate(response.parsed)
        return None

    @classmethod
    def find_similar_jobs(
        cls, db: Session, user: User, query_text: str, limit: int = 5
    ) -> list[JobDescription]:
        recent_jobs = (
            db.query(JobDescription)
            .filter(JobDescription.user_id == user.id)
            .order_by(JobDescription.id.desc())
            .limit(limit)
            .all()
        )

        query_vec = cls.embed_text(query_text)
        if not query_vec:
            return recent_jobs

        matched_jobs = (
            db.query(JobDescription)
            .filter(
                JobDescription.user_id == user.id,
                JobDescription.embedding.is_not(None),
            )
            .order_by(JobDescription.embedding.cosine_distance(query_vec))
            .limit(limit)
            .all()
        )
        return matched_jobs or recent_jobs