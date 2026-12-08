from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class InterviewQuestion(BaseModel):
    index: int = Field(..., ge=0)
    skill: str
    question: str
    difficulty: str = "intermediate"


class InterviewQuestionsPayload(BaseModel):
    questions: list[InterviewQuestion] = Field(..., min_length=1, max_length=10)


class InterviewAnswerRequest(BaseModel):
    question_index: int | None = Field(default=None, ge=0)
    answer: str = Field(..., min_length=2, max_length=5000)


class InterviewAnswerEvaluation(BaseModel):
    score: float = Field(..., ge=1.0, le=10.0)
    missing_points: list[str] = Field(default_factory=list)
    senior_sample_answer: str
    feedback: str


class InterviewTranscriptEntry(InterviewAnswerEvaluation):
    question_index: int
    skill: str
    question: str
    answer: str


class InterviewSessionResponse(BaseModel):
    id: int
    user_id: int
    job_id: int
    questions_json: list[InterviewQuestion] = Field(default_factory=list)
    transcript_json: list[InterviewTranscriptEntry] = Field(default_factory=list)
    overall_score: float | None = None
    feedback: str | None = None
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
