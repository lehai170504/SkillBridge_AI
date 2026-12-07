from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RoadmapStep(BaseModel):
    week: int = Field(..., ge=1)
    topic: str = Field(..., min_length=2)
    action_items: list[str] = Field(default_factory=list)


class SkillGapAnalysisResult(BaseModel):
    match_score: float = Field(..., ge=0.0, le=100.0)
    summary: str
    matched_skills: list[str] = Field(default_factory=list)
    missing_gaps: list[str] = Field(default_factory=list)
    study_roadmap: list[RoadmapStep] = Field(default_factory=list)


class AnalysisReportResponse(SkillGapAnalysisResult):
    id: int
    user_id: int
    job_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)