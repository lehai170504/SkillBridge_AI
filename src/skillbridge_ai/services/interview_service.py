from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from skillbridge_ai.models.analysis import AnalysisReport
from skillbridge_ai.models.interview import InterviewSession
from skillbridge_ai.models.job import JobDescription
from skillbridge_ai.models.user import User
from skillbridge_ai.schemas.interview import (
    InterviewAnswerEvaluation,
    InterviewAnswerRequest,
    InterviewQuestion,
    InterviewTranscriptEntry,
)
from skillbridge_ai.services.ai_service import AIService
from skillbridge_ai.services.auth_service import AuthService
from skillbridge_ai.services.job_service import JobService


class InterviewService:
    @staticmethod
    def _fallback_questions(
        job: JobDescription, missing_skills: list[str]
    ) -> list[InterviewQuestion]:
        target_skills = missing_skills or job.extracted_skills or [
            "system design",
            "database indexing",
            "api performance",
            "docker",
            "testing",
        ]
        templates = [
            "Khi triển khai {skill} vào hệ thống production cho vị trí {title}, "
            "bạn sẽ thiết kế kiến trúc và xử lý bottleneck như thế nào?",
            "Hãy mô tả một sự cố thực tế hoặc tình huống debugging khó liên quan đến {skill} "
            "và cách bạn khoanh vùng nguyên nhân gốc rễ.",
            "So sánh các trade-off quan trọng khi lựa chọn và cấu hình {skill} "
            "trong hệ thống có tải cao.",
            "Bạn áp dụng chiến lược bảo mật, logging và monitoring gì khi vận hành {skill}?",
            "Nếu phải tối ưu hiệu năng hoặc chi phí cho thành phần dùng {skill} "
            "trong dự án {title}, "
            "bạn sẽ đo đạc và cải tiến theo thứ tự nào?",
        ]
        questions: list[InterviewQuestion] = []
        for idx in range(5):
            skill = target_skills[idx % len(target_skills)]
            difficulty = "intermediate" if idx < 3 else "senior"
            questions.append(
                InterviewQuestion(
                    index=idx,
                    skill=skill,
                    question=templates[idx].format(skill=skill, title=job.title),
                    difficulty=difficulty,
                )
            )
        return questions

    @staticmethod
    def _fallback_evaluation(
        skill: str, question: str, candidate_answer: str
    ) -> InterviewAnswerEvaluation:
        words = len(candidate_answer.split())
        has_skill_mention = skill.lower() in candidate_answer.lower()
        base_score = 5.0 + (2.0 if words >= 20 else 0.5) + (1.5 if has_skill_mention else 0.0)
        score = min(9.0, round(base_score, 1))
        missing = []
        if words < 20:
            missing.append("Cần trình bày chi tiết hơn về kiến trúc, trade-off và số liệu đo đạc.")
        if not has_skill_mention:
            missing.append(f"Chưa đề cập trực tiếp tới cơ chế cốt lõi của {skill}.")

        return InterviewAnswerEvaluation(
            score=score,
            missing_points=missing or ["Có thể bổ sung thêm ví dụ metric thực tế khi vận hành."],
            senior_sample_answer=(
                f"Ở mức Senior với {skill}, cần nêu rõ: (1) Bối cảnh & ràng buộc hệ thống, "
                f"(2) Lựa chọn thiết kế và trade-off cụ thể của {skill}, "
                "(3) Cách đo lường bằng latency/throughput/error-rate và phương án rollback "
                "khi có sự cố."
            ),
            feedback=(
                f"Câu trả lời đã chạm đúng hướng cho câu hỏi về {skill}. "
                "Nên bổ sung thêm số liệu cụ thể và tình huống edge-case."
            ),
        )

    @classmethod
    def start_interview(
        cls, db: Session, user: User, job_id: int
    ) -> InterviewSession:
        job = (
            db.query(JobDescription)
            .filter(JobDescription.id == job_id, JobDescription.user_id == user.id)
            .first()
        )
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job description not found",
            )

        profile = AuthService.get_or_create_profile(db=db, user=user)
        cv_combined = "\n".join(
            part for part in [profile.cv_raw_text or "", " ".join(profile.skills or [])] if part
        )

        latest_report = (
            db.query(AnalysisReport)
            .filter(AnalysisReport.job_id == job_id, AnalysisReport.user_id == user.id)
            .order_by(AnalysisReport.id.desc())
            .first()
        )
        if latest_report and latest_report.missing_gaps:
            missing_skills = list(latest_report.missing_gaps)
        else:
            cv_skills = set(JobService.extract_basic_skills(cv_combined))
            job_skills = set(
                job.extracted_skills or JobService.extract_basic_skills(job.raw_content)
            )
            missing_skills = sorted(job_skills - cv_skills)

        questions: list[InterviewQuestion] | None = None
        try:
            questions = AIService.generate_interview_questions(
                job=job, missing_skills=missing_skills, cv_text=cv_combined
            )
        except Exception:
            questions = None

        if not questions:
            questions = cls._fallback_questions(job=job, missing_skills=missing_skills)

        session = InterviewSession(
            user_id=user.id,
            job_id=job.id,
            questions_json=[q.model_dump() for q in questions[:5]],
            transcript_json=[],
            status="in_progress",
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        return session

    @classmethod
    def submit_answer(
        cls,
        db: Session,
        user: User,
        session_id: int,
        payload: InterviewAnswerRequest,
    ) -> InterviewSession:
        session = (
            db.query(InterviewSession)
            .filter(
                InterviewSession.id == session_id,
                InterviewSession.user_id == user.id,
            )
            .first()
        )
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Interview session not found",
            )
        if session.status == "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Interview session is already completed",
            )

        questions = list(session.questions_json or [])
        transcript = list(session.transcript_json or [])
        answered_indices = {entry["question_index"] for entry in transcript}

        target_index = (
            payload.question_index
            if payload.question_index is not None
            else next(
                (q["index"] for q in questions if q["index"] not in answered_indices),
                None,
            )
        )
        if target_index is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="All questions have already been answered",
            )

        target_q = next((q for q in questions if q["index"] == target_index), None)
        if not target_q:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Question index {target_index} not found in session",
            )
        if target_index in answered_indices:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Question index {target_index} has already been answered",
            )

        job = (
            db.query(JobDescription)
            .filter(JobDescription.id == session.job_id)
            .first()
        )
        evaluation: InterviewAnswerEvaluation | None = None
        if job:
            try:
                evaluation = AIService.evaluate_interview_answer(
                    job=job,
                    question=target_q["question"],
                    skill=target_q["skill"],
                    candidate_answer=payload.answer,
                )
            except Exception:
                evaluation = None

        if evaluation is None:
            evaluation = cls._fallback_evaluation(
                skill=target_q["skill"],
                question=target_q["question"],
                candidate_answer=payload.answer,
            )

        entry = InterviewTranscriptEntry(
            question_index=target_q["index"],
            skill=target_q["skill"],
            question=target_q["question"],
            answer=payload.answer,
            score=evaluation.score,
            missing_points=evaluation.missing_points,
            senior_sample_answer=evaluation.senior_sample_answer,
            feedback=evaluation.feedback,
        )
        transcript.append(entry.model_dump())
        session.transcript_json = transcript

        if len(transcript) >= len(questions):
            avg_score = round(
                sum(item["score"] for item in transcript) / len(transcript), 1
            )
            session.overall_score = avg_score
            session.status = "completed"
            session.feedback = (
                f"Hoàn thành {len(transcript)}/{len(questions)} câu hỏi với điểm trung bình "
                f"{avg_score}/10. Tập trung ôn lại các điểm thiếu sót đã ghi nhận ở từng câu."
            )

        db.commit()
        db.refresh(session)
        return session

    @staticmethod
    def get_session(
        db: Session, user: User, session_id: int
    ) -> InterviewSession:
        session = (
            db.query(InterviewSession)
            .filter(
                InterviewSession.id == session_id,
                InterviewSession.user_id == user.id,
            )
            .first()
        )
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Interview session not found",
            )
        return session

    @staticmethod
    def list_job_sessions(
        db: Session, user: User, job_id: int
    ) -> list[InterviewSession]:
        return (
            db.query(InterviewSession)
            .filter(
                InterviewSession.job_id == job_id,
                InterviewSession.user_id == user.id,
            )
            .order_by(InterviewSession.id.desc())
            .all()
        )
