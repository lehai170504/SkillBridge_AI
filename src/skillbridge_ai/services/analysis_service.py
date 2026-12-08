import json
from collections.abc import Iterator
from io import BytesIO

from docx import Document
from docx.shared import Mm, Pt
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from skillbridge_ai.models.analysis import AnalysisReport
from skillbridge_ai.models.job import JobDescription
from skillbridge_ai.models.user import User
from skillbridge_ai.schemas.analysis import (
    RoadmapStep,
    SkillGapAnalysisResult,
    TailoredBulletItem,
    TailoredCVResponse,
)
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
    def prepare_gap_analysis_context(
        cls, db: Session, user: User, job_id: int
    ) -> tuple[JobDescription, str, str]:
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

        relevant_chunks = AIService.retrieve_relevant_cv_chunks(
            db=db,
            user=user,
            query_text=f"{job.title}\n{job.raw_content}",
            limit=5,
        )
        llm_cv_context = (
            "\n\n".join(
                f"[{chunk.section_type.upper()}]\n{chunk.content}"
                for chunk in relevant_chunks
            )
            if relevant_chunks
            else cv_combined
        )
        return job, cv_combined, llm_cv_context

    @staticmethod
    def _save_report(
        db: Session,
        user: User,
        job: JobDescription,
        result: SkillGapAnalysisResult,
    ) -> AnalysisReport:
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

    @classmethod
    def run_gap_analysis(cls, db: Session, user: User, job_id: int) -> AnalysisReport:
        job, cv_combined, llm_cv_context = cls.prepare_gap_analysis_context(
            db=db, user=user, job_id=job_id
        )

        result: SkillGapAnalysisResult | None = None
        try:
            result = AIService.generate_gap_analysis_with_llm(cv_text=llm_cv_context, job=job)
        except Exception:
            result = None

        if result is None:
            result = cls._analyze_heuristic(cv_text=cv_combined, job=job)

        return cls._save_report(db=db, user=user, job=job, result=result)

    @classmethod
    def stream_gap_analysis_events(
        cls,
        db: Session,
        user: User,
        job: JobDescription,
        cv_combined: str,
        llm_cv_context: str,
    ) -> Iterator[str]:
        collected_chunks: list[str] = []
        try:
            for chunk in AIService.stream_gap_analysis_with_llm(
                cv_text=llm_cv_context, job=job
            ):
                if chunk:
                    collected_chunks.append(chunk)
                    payload = json.dumps(
                        {"type": "chunk", "content": chunk}, ensure_ascii=False
                    )
                    yield f"data: {payload}\n\n"
        except Exception:
            pass

        heuristic_result = cls._analyze_heuristic(cv_text=cv_combined, job=job)
        if not collected_chunks:
            fallback_text = (
                f"{heuristic_result.summary}\n\n"
                + "\n".join(
                    f"- Tuần {step.week}: {step.topic}"
                    for step in heuristic_result.study_roadmap
                )
            ).strip()
            collected_chunks.append(fallback_text)
            payload = json.dumps(
                {"type": "chunk", "content": fallback_text}, ensure_ascii=False
            )
            yield f"data: {payload}\n\n"

        full_text = "".join(collected_chunks).strip()
        final_result = SkillGapAnalysisResult(
            match_score=heuristic_result.match_score,
            summary=full_text or heuristic_result.summary,
            matched_skills=heuristic_result.matched_skills,
            missing_gaps=heuristic_result.missing_gaps,
            study_roadmap=heuristic_result.study_roadmap,
        )
        report = cls._save_report(db=db, user=user, job=job, result=final_result)
        done_payload = json.dumps(
            {
                "type": "done",
                "report_id": report.id,
                "match_score": report.match_score,
            },
            ensure_ascii=False,
        )
        yield f"data: {done_payload}\n\n"

    @staticmethod
    def _tailor_heuristic(cv_text: str, job: JobDescription) -> TailoredCVResponse:
        cv_skills = set(JobService.extract_basic_skills(cv_text))
        job_skills = set(job.extracted_skills or JobService.extract_basic_skills(job.raw_content))
        matched = sorted(cv_skills & job_skills)
        missing = sorted(job_skills - cv_skills)

        lines = [
            line.strip(" -•*\t")
            for line in cv_text.splitlines()
            if len(line.strip(" -•*\t")) >= 15
        ]
        bullets: list[TailoredBulletItem] = []
        for line in lines[:4]:
            line_matched = [kw for kw in matched if kw in line.lower()]
            suffix = (
                f" (Nổi bật kỹ năng liên quan JD: {', '.join(matched)})"
                if matched and not line_matched
                else ""
            )
            bullets.append(
                TailoredBulletItem(
                    original_text=line,
                    improved_text=f"{line}{suffix}",
                    reason=(
                        "Làm rõ từ khóa kỹ thuật khớp với yêu cầu ATS của JD "
                        "mà vẫn giữ nguyên nội dung gốc."
                    ),
                    matched_keywords=line_matched or matched[:3],
                )
            )

        matched_str = ", ".join(matched) if matched else "các kỹ năng nền tảng hiện có"
        tips = [
            f"Đưa các từ khóa đã xác thực ({matched_str}) lên phần Summary và Skills.",
            "Sử dụng động từ hành động mạnh (Built, Designed, Optimized) kèm kết quả "
            "đo lường thực tế.",
        ]
        if missing:
            tips.append(
                f"Lưu ý các kỹ năng JD yêu cầu nhưng chưa có trong CV ({', '.join(missing)}): "
                "chỉ bổ sung sau khi đã thực hành thực tế, không liệt kê khống."
            )

        return TailoredCVResponse(
            tailored_summary=(
                f"Ứng viên hướng tới vị trí {job.title} với thế mạnh đã kiểm chứng về "
                f"{matched_str}."
            ),
            rewritten_bullets=bullets,
            ats_optimization_tips=tips,
        )

    @classmethod
    def tailor_cv_for_job(
        cls, db: Session, user: User, job_id: int
    ) -> TailoredCVResponse:
        job, cv_combined, llm_cv_context = cls.prepare_gap_analysis_context(
            db=db, user=user, job_id=job_id
        )

        result: TailoredCVResponse | None = None
        try:
            result = AIService.generate_tailored_cv(cv_text=llm_cv_context, job=job)
        except Exception:
            result = None

        if result is None:
            result = cls._tailor_heuristic(cv_text=cv_combined, job=job)

        return result

    @staticmethod
    def build_tailored_cv_docx(
        user: User,
        job: JobDescription,
        tailored: TailoredCVResponse,
    ) -> BytesIO:
        doc = Document()
        section = doc.sections[0]
        section.page_width = Mm(210)
        section.page_height = Mm(297)
        section.top_margin = Mm(18)
        section.bottom_margin = Mm(18)
        section.left_margin = Mm(20)
        section.right_margin = Mm(20)

        normal_style = doc.styles["Normal"]
        normal_style.font.name = "Calibri"
        normal_style.font.size = Pt(10.5)

        title_p = doc.add_heading(user.full_name, level=0)
        title_p.paragraph_format.space_after = Pt(2)

        subtitle_p = doc.add_paragraph(
            f"Target Role: {job.title}"
            + (f" — {job.company}" if job.company else "")
            + f" | Email: {user.email}"
        )
        subtitle_p.paragraph_format.space_after = Pt(10)

        doc.add_heading("PROFESSIONAL SUMMARY", level=1)
        doc.add_paragraph(tailored.tailored_summary)

        if tailored.rewritten_bullets:
            doc.add_heading("EXPERIENCE & PROJECT HIGHLIGHTS (ATS-TAILORED)", level=1)
            for item in tailored.rewritten_bullets:
                bullet_p = doc.add_paragraph(item.improved_text, style="List Bullet")
                bullet_p.paragraph_format.space_after = Pt(3)

        all_keywords: list[str] = []
        for item in tailored.rewritten_bullets:
            for kw in item.matched_keywords:
                if kw not in all_keywords:
                    all_keywords.append(kw)
        if all_keywords:
            doc.add_heading("MATCHED CORE KEYWORDS", level=1)
            doc.add_paragraph(", ".join(all_keywords))

        if tailored.ats_optimization_tips:
            doc.add_heading("ATS OPTIMIZATION NOTES", level=1)
            for tip in tailored.ats_optimization_tips:
                doc.add_paragraph(tip, style="List Bullet")

        buffer = BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        return buffer