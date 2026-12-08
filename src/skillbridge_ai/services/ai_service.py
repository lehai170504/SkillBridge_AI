import math
import re
from collections.abc import Iterator
from typing import TypeVar

from google import genai
from google.genai import types
from sqlalchemy import func
from sqlalchemy.orm import Session

from skillbridge_ai.core.config import settings
from skillbridge_ai.models.cv_chunk import CVChunk
from skillbridge_ai.models.job import JobDescription
from skillbridge_ai.models.user import User
from skillbridge_ai.schemas.analysis import SkillGapAnalysisResult, TailoredCVResponse
from skillbridge_ai.schemas.interview import (
    InterviewAnswerEvaluation,
    InterviewQuestion,
    InterviewQuestionsPayload,
)

T = TypeVar("T", JobDescription, CVChunk)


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
    def stream_gap_analysis_with_llm(
        cls, cv_text: str, job: JobDescription
    ) -> Iterator[str]:
        client = cls._get_client()
        if not client:
            return

        prompt = (
            "Bạn là AI Career & Technical Mentor. Hãy đối chiếu CV ứng viên và JD dưới đây, "
            "đánh giá mức độ phù hợp, kỹ năng đã khớp, lỗ hổng kỹ năng và lộ trình "
            "học bù đắp theo tuần. "
            "Trả lời tiếng Việt rõ ràng bằng Markdown, thực tế, tập trung vào hành động cụ thể.\n\n"
            f"=== CV ===\n{cv_text[:4000]}\n\n"
            f"=== JD ({job.title} - {job.company or 'N/A'}) ===\n{job.raw_content[:4000]}"
        )
        stream = client.models.generate_content_stream(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.2),
        )
        for chunk in stream:
            if chunk.text:
                yield chunk.text

    @classmethod
    def generate_tailored_cv(
        cls, cv_text: str, job: JobDescription
    ) -> TailoredCVResponse | None:
        client = cls._get_client()
        if not client:
            return None

        prompt = (
            "Bạn là chuyên gia tối ưu CV & ATS (Applicant Tracking System). "
            "Hãy viết lại phần tóm tắt (tailored_summary) và các gạch đầu dòng kinh nghiệm/dự án "
            "trong CV gốc để tối ưu hóa sự phù hợp với từ khóa của JD dưới đây.\n"
            "NGUYÊN TẮC BẮT BUỘC:\n"
            "1. TUYỆT ĐỐI TRUNG THỰC: Chỉ diễn đạt lại, làm nổi bật và chuẩn hóa thuật ngữ cho "
            "những kỹ năng/kinh nghiệm THỰC SỰ CÓ trong CV gốc.\n"
            "2. KHÔNG BỊA ĐẶT: Tuyệt đối không thêm công nghệ, số liệu, chức danh hoặc dự án "
            "không có trong CV gốc.\n"
            "3. Với mỗi mục trong rewritten_bullets, giữ nguyên original_text từ CV gốc, "
            "viết improved_text sắc bén theo chuẩn ATS, giải thích ngắn gọn trong reason "
            "và liệt kê các từ khóa JD đã khớp trong matched_keywords.\n\n"
            f"=== CV GỐC ===\n{cv_text[:4500]}\n\n"
            f"=== JD ({job.title} - {job.company or 'N/A'}) ===\n{job.raw_content[:4000]}"
        )
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=TailoredCVResponse,
                temperature=0.2,
            ),
        )
        if response.parsed:
            return TailoredCVResponse.model_validate(response.parsed)
        return None

    @classmethod
    def generate_interview_questions(
        cls, job: JobDescription, missing_skills: list[str], cv_text: str
    ) -> list[InterviewQuestion] | None:
        client = cls._get_client()
        if not client:
            return None

        focus_skills = ", ".join(missing_skills) if missing_skills else ", ".join(
            job.extracted_skills or ["System Design", "Backend Architecture"]
        )
        prompt = (
            "Bạn là Senior Technical Interviewer. Dựa trên JD và các kỹ năng còn thiếu "
            "(missing_skills) của ứng viên, hãy tạo đúng 5 câu hỏi phỏng vấn kỹ thuật "
            "thực chiến (scenario-based / debugging / architecture) xoáy sâu vào các lỗ hổng đó.\n"
            "Trả lời bằng tiếng Việt rõ ràng, index đánh số từ 0 đến 4.\n\n"
            f"=== MISSING SKILLS ===\n{focus_skills}\n\n"
            f"=== JD ({job.title} - {job.company or 'N/A'}) ===\n{job.raw_content[:3500]}\n\n"
            f"=== TÓM TẮT CV ===\n{cv_text[:2000]}"
        )
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=InterviewQuestionsPayload,
                temperature=0.3,
            ),
        )
        if response.parsed:
            payload = InterviewQuestionsPayload.model_validate(response.parsed)
            return payload.questions[:5]
        return None

    @classmethod
    def evaluate_interview_answer(
        cls,
        job: JobDescription,
        question: str,
        skill: str,
        candidate_answer: str,
    ) -> InterviewAnswerEvaluation | None:
        client = cls._get_client()
        if not client:
            return None

        prompt = (
            "Bạn là Senior Technical Interviewer. Hãy chấm điểm câu trả lời của ứng viên "
            "trên thang 1-10, chỉ ra các điểm còn thiếu sót (missing_points), nhận xét ngắn gọn "
            "(feedback) và viết 1 câu trả lời mẫu chuẩn Senior (senior_sample_answer).\n"
            "Trả lời bằng tiếng Việt thực tế, súc tích.\n\n"
            f"=== VỊ TRÍ ===\n{job.title} ({job.company or 'N/A'})\n"
            f"=== KỸ NĂNG ===\n{skill}\n"
            f"=== CÂU HỎI ===\n{question}\n"
            f"=== CÂU TRẢ LỜI CỦA ỨNG VIÊN ===\n{candidate_answer[:4000]}"
        )
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=InterviewAnswerEvaluation,
                temperature=0.2,
            ),
        )
        if response.parsed:
            return InterviewAnswerEvaluation.model_validate(response.parsed)
        return None

    @staticmethod
    def reciprocal_rank_fusion(
        semantic_ids: list[int],
        keyword_ids: list[int],
        k: int = 60,
    ) -> list[int]:
        scores: dict[int, float] = {}
        for rank, item_id in enumerate(semantic_ids, start=1):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + rank)
        for rank, item_id in enumerate(keyword_ids, start=1):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + rank)

        return [
            item_id
            for item_id, _ in sorted(scores.items(), key=lambda x: (-x[1], x[0]))
        ]

    @staticmethod
    def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
        if not vec_a or not vec_b or len(vec_a) != len(vec_b):
            return 0.0
        dot = sum(a * b for a, b in zip(vec_a, vec_b, strict=False))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        return dot / (norm_a * norm_b)

    @staticmethod
    def _keyword_score(query: str, text: str) -> int:
        tokens = [tok for tok in re.findall(r"[a-zA-Z0-9_+#.-]+", query.lower()) if len(tok) >= 2]
        if not tokens:
            return 0
        lowered = text.lower()
        return sum(lowered.count(tok) for tok in set(tokens))

    @staticmethod
    def _is_postgresql(db: Session) -> bool:
        bind = db.get_bind()
        return bind is not None and bind.dialect.name == "postgresql"

    @classmethod
    def _hybrid_rank_models(
        cls,
        db: Session,
        model_cls: type[T],
        user_id: int,
        query_text: str,
        text_getter,
        limit: int,
        rrf_k: int = 60,
    ) -> list[T]:
        candidate_limit = max(limit * 3, 20)
        query_vec = cls.embed_text(query_text)

        if cls._is_postgresql(db):
            semantic_ids: list[int] = []
            if query_vec:
                semantic_rows = (
                    db.query(model_cls.id)
                    .filter(
                        model_cls.user_id == user_id,
                        model_cls.embedding.is_not(None),
                    )
                    .order_by(model_cls.embedding.cosine_distance(query_vec))
                    .limit(candidate_limit)
                    .all()
                )
                semantic_ids = [row[0] for row in semantic_rows]

            ts_query = func.plainto_tsquery("simple", query_text)
            keyword_rows = (
                db.query(model_cls.id)
                .filter(
                    model_cls.user_id == user_id,
                    model_cls.search_vector.is_not(None),
                    model_cls.search_vector.op("@@")(ts_query),
                )
                .order_by(func.ts_rank(model_cls.search_vector, ts_query).desc())
                .limit(candidate_limit)
                .all()
            )
            keyword_ids = [row[0] for row in keyword_rows]

            fused_ids = cls.reciprocal_rank_fusion(semantic_ids, keyword_ids, k=rrf_k)[:limit]
            if not fused_ids:
                return []

            items = db.query(model_cls).filter(model_cls.id.in_(fused_ids)).all()
            item_map = {item.id: item for item in items}
            return [item_map[item_id] for item_id in fused_ids if item_id in item_map]

        # SQLite / non-PostgreSQL fallback for tests
        all_items = (
            db.query(model_cls)
            .filter(model_cls.user_id == user_id)
            .order_by(model_cls.id.desc())
            .all()
        )
        if not all_items:
            return []

        semantic_ids = []
        if query_vec:
            with_emb = [
                (item.id, cls._cosine_similarity(query_vec, list(item.embedding)))
                for item in all_items
                if item.embedding is not None
            ]
            with_emb.sort(key=lambda x: (-x[1], x[0]))
            semantic_ids = [item_id for item_id, _ in with_emb[:candidate_limit]]

        with_kw = [
            (item.id, cls._keyword_score(query_text, text_getter(item)))
            for item in all_items
        ]
        with_kw = [(item_id, score) for item_id, score in with_kw if score > 0]
        with_kw.sort(key=lambda x: (-x[1], x[0]))
        keyword_ids = [item_id for item_id, _ in with_kw[:candidate_limit]]

        fused_ids = cls.reciprocal_rank_fusion(semantic_ids, keyword_ids, k=rrf_k)[:limit]
        if not fused_ids:
            return []

        item_map = {item.id: item for item in all_items}
        return [item_map[item_id] for item_id in fused_ids if item_id in item_map]

    @classmethod
    def find_similar_jobs(
        cls, db: Session, user: User, query_text: str, limit: int = 5
    ) -> list[JobDescription]:
        matched_jobs = cls._hybrid_rank_models(
            db=db,
            model_cls=JobDescription,
            user_id=user.id,
            query_text=query_text,
            text_getter=lambda j: f"{j.title} {j.company or ''} {j.raw_content}",
            limit=limit,
        )
        if matched_jobs:
            return matched_jobs

        return (
            db.query(JobDescription)
            .filter(JobDescription.user_id == user.id)
            .order_by(JobDescription.id.desc())
            .limit(limit)
            .all()
        )

    @classmethod
    def retrieve_relevant_cv_chunks(
        cls, db: Session, user: User, query_text: str, limit: int = 5
    ) -> list[CVChunk]:
        matched_chunks = cls._hybrid_rank_models(
            db=db,
            model_cls=CVChunk,
            user_id=user.id,
            query_text=query_text,
            text_getter=lambda c: f"{c.section_type} {c.content}",
            limit=limit,
        )
        if matched_chunks:
            return matched_chunks

        return (
            db.query(CVChunk)
            .filter(CVChunk.user_id == user.id)
            .order_by(CVChunk.id.asc())
            .limit(limit)
            .all()
        )
