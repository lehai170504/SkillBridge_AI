from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from skillbridge_ai.models.analysis import AnalysisReport
from skillbridge_ai.models.job import JobDescription
from skillbridge_ai.models.user import User
from skillbridge_ai.schemas.analysis import RoadmapStep, SkillGapAnalysisResult
from skillbridge_ai.services.ai_service import AIService
from skillbridge_ai.services.auth_service import AuthService
from skillbridge_ai.services.job_service import JobService


class AnalysisService:
    @staticmethod
    def _analyze_heuristic(cv_text: str, job: JobDescription) -> SkillGapAnalysisResult:
        cv_skills = set(JobService.extract_basic_skills(cv_text))
        job_skills = set(job.extracted_skills or JobService.extract_basic_skills(job.raw_content))

        if not job_skills:
            return SkillGapAnalysisResult(
                match_score=70.0,
                summary="JD chưa liệt kê rõ từ khóa kỹ thuật chuẩn; cần rà soát yêu cầu chi tiết.",
                matched_skills=sorted(cv_skills),
                missing_gaps=[],
                study_roadmap=[
                    RoadmapStep(
                        week=1,
                        topic="Đọc kỹ yêu cầu nghiệp vụ & kiến trúc hệ thống trong JD",
                        action_items=["Liệt kê các bài toán cốt lõi", 
                        "Đối chiếu dự án cá nhân tương đương"],
                    )
                ],
            )

        matched = sorted(cv_skills & job_skills)
        missing = sorted(job_skills - cv_skills)
        score = round((len(matched) / len(job_skills)) * 100, 1)

        roadmap: list[RoadmapStep] = []
        for idx, skill in enumerate(missing, start=1):
            roadmap.append(
                RoadmapStep(
                    week=idx,
                    topic=f"Bổ sung & thực hành {skill.upper()}",
                    action_items=[
                        f"Làm 1 mini module áp dụng {skill} vào dự án thực tế",
                        f"Chuẩn bị câu trả lời phỏng vấn tình huống liên quan {skill}",
                    ],
                )
            )

        missing_text = ", ".join(missing) if missing else "không có lỗ hổng từ khóa lớn"
        summary = (
            f"Độ khớp sơ bộ {score}% ({len(matched)}/{len(job_skills)} kỹ năng cốt lõi). "
            f"Ưu tiên lấp lỗ hổng: {missing_text}."
        )

        return SkillGapAnalysisResult(
            match_score=score,
            summary=summary,
            matched_skills=matched,
            missing_gaps=missing,
            study_roadmap=roadmap,
        )

    @classmethod
    def run_gap_analysis(cls, db: Session, user: User, job_id: int) -> AnalysisReport:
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
        if not cv_combined.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please update CV text or profile skills before running analysis",
            )

        result: SkillGapAnalysisResult | None = None
        try:
            result = AIService.generate_gap_analysis_with_llm(cv_text=cv_combined, job=job)
        except Exception:
            result = None

        if result is None:
            result = cls._analyze_heuristic(cv_text=cv_combined, job=job)

        report = AnalysisReport(
            user_id=user.id,
            job_id=job.id,
            match_score=result.match_score,
            summary=result.summary,
            matched_skills=result.matched_skills,
            missing_gaps=result.missing_gaps,
            study_roadmap=[step.model_dump() for step in result.study_roadmap],
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        return report