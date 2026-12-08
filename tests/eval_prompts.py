import argparse
import json
from dataclasses import dataclass

from skillbridge_ai.models.job import JobDescription
from skillbridge_ai.schemas.analysis import (
    SkillGapAnalysisResult,
    TailoredBulletItem,
    TailoredCVResponse,
)
from skillbridge_ai.services.ai_service import AIService
from skillbridge_ai.services.analysis_service import AnalysisService
from skillbridge_ai.services.job_service import JobService


@dataclass(frozen=True)
class EvalSample:
    name: str
    cv_text: str
    job_title: str
    job_content: str
    cv_skills: set[str]


EVAL_DATASET: list[EvalSample] = [
    EvalSample(
        name="python_fastapi_backend",
        cv_text=(
            "Summary\nBackend engineer with 3 years of experience.\n"
            "Skills\nPython, FastAPI, PostgreSQL, Docker, Git\n"
            "Experience\n- Built REST APIs with FastAPI and PostgreSQL.\n"
            "- Containerized services using Docker."
        ),
        job_title="Senior Python Backend Engineer",
        job_content=(
            "Requirements: Python, FastAPI, PostgreSQL, Docker, Kubernetes, AWS, Redis."
        ),
        cv_skills={"python", "fastapi", "postgresql", "docker", "git"},
    ),
    EvalSample(
        name="rag_ai_engineer",
        cv_text=(
            "Summary\nAI engineer focusing on LLM and RAG.\n"
            "Skills\nPython, FastAPI, PostgreSQL, RAG, LLM\n"
            "Projects\n- Built hybrid search RAG pipeline with pgvector."
        ),
        job_title="AI RAG Engineer",
        job_content="Looking for Python, RAG, LLM, Kubernetes, TypeScript.",
        cv_skills={"python", "fastapi", "postgresql", "rag", "llm"},
    ),
]


def measure_hallucination_rate(
    claimed_skills: list[str], cv_text: str, allowed_skills: set[str]
) -> tuple[float, list[str]]:
    if not claimed_skills:
        return 0.0, []
    lowered_cv = cv_text.lower()
    hallucinated = [
        skill
        for skill in claimed_skills
        if skill.lower() not in allowed_skills and skill.lower() not in lowered_cv
    ]
    rate = round(len(hallucinated) / len(claimed_skills), 4)
    return rate, hallucinated


def evaluate_gap_analysis_output(
    sample: EvalSample, raw_result: SkillGapAnalysisResult | dict
) -> dict:
    validated = SkillGapAnalysisResult.model_validate(raw_result)
    hallucination_rate, hallucinated = measure_hallucination_rate(
        validated.matched_skills, sample.cv_text, sample.cv_skills
    )
    return {
        "sample": sample.name,
        "schema_valid": True,
        "match_score": validated.match_score,
        "matched_count": len(validated.matched_skills),
        "hallucination_rate": hallucination_rate,
        "hallucinated_skills": hallucinated,
    }


def evaluate_tailored_cv_output(
    sample: EvalSample, raw_result: TailoredCVResponse | dict
) -> dict:
    validated = TailoredCVResponse.model_validate(raw_result)
    all_keywords = [
        kw
        for bullet in validated.rewritten_bullets
        for kw in bullet.matched_keywords
    ]
    hallucination_rate, hallucinated = measure_hallucination_rate(
        all_keywords, sample.cv_text, sample.cv_skills
    )
    return {
        "sample": sample.name,
        "schema_valid": True,
        "bullet_count": len(validated.rewritten_bullets),
        "hallucination_rate": hallucination_rate,
        "hallucinated_keywords": hallucinated,
    }


def test_eval_gap_analysis_schema_and_zero_hallucination():
    for sample in EVAL_DATASET:
        job = JobDescription(
            user_id=1,
            title=sample.job_title,
            company="EvalCorp",
            raw_content=sample.job_content,
            extracted_skills=JobService.extract_basic_skills(sample.job_content),
        )
        result = AnalysisService._analyze_heuristic(cv_text=sample.cv_text, job=job)
        report = evaluate_gap_analysis_output(sample, result)
        assert report["schema_valid"] is True
        assert report["hallucination_rate"] == 0.0
        assert report["hallucinated_skills"] == []


def test_eval_tailored_cv_schema_and_zero_hallucination():
    for sample in EVAL_DATASET:
        job = JobDescription(
            user_id=1,
            title=sample.job_title,
            company="EvalCorp",
            raw_content=sample.job_content,
            extracted_skills=JobService.extract_basic_skills(sample.job_content),
        )
        result = AnalysisService._tailor_heuristic(cv_text=sample.cv_text, job=job)
        report = evaluate_tailored_cv_output(sample, result)
        assert report["schema_valid"] is True
        assert report["hallucination_rate"] == 0.0
        assert report["hallucinated_keywords"] == []


def test_eval_hallucination_detector_catches_fabricated_skills():
    sample = EVAL_DATASET[0]
    fabricated = TailoredCVResponse(
        tailored_summary="Senior engineer",
        rewritten_bullets=[
            TailoredBulletItem(
                original_text="Built REST APIs with FastAPI.",
                improved_text="Built REST APIs with FastAPI and Kubernetes.",
                reason="Added keyword",
                matched_keywords=["FastAPI", "Kubernetes"],
            )
        ],
        ats_optimization_tips=[],
    )
    report = evaluate_tailored_cv_output(sample, fabricated)
    assert report["hallucination_rate"] == 0.5
    assert report["hallucinated_keywords"] == ["Kubernetes"]


def run_evaluation(live: bool = False) -> list[dict]:
    reports: list[dict] = []
    for sample in EVAL_DATASET:
        job = JobDescription(
            user_id=1,
            title=sample.job_title,
            company="EvalCorp",
            raw_content=sample.job_content,
            extracted_skills=JobService.extract_basic_skills(sample.job_content),
        )
        gap_res = (
            AIService.generate_gap_analysis_with_llm(sample.cv_text, job)
            if live
            else None
        ) or AnalysisService._analyze_heuristic(sample.cv_text, job)

        tailor_res = (
            AIService.generate_tailored_cv(sample.cv_text, job) if live else None
        ) or AnalysisService._tailor_heuristic(sample.cv_text, job)

        reports.append(
            {
                "gap_analysis": evaluate_gap_analysis_output(sample, gap_res),
                "tailored_cv": evaluate_tailored_cv_output(sample, tailor_res),
            }
        )
    return reports


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run SkillBridge AI LLM Evaluation")
    parser.add_argument("--live", action="store_true", help="Call live Gemini API")
    args = parser.parse_args()
    print(json.dumps(run_evaluation(live=args.live), indent=2, ensure_ascii=False))
