from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class JobCreate(BaseModel):
    title: str = Field(..., min_length=2, examples=["Junior Python Backend Developer"])
    company: str | None = Field(None, examples=["TechCorp Vietnam"])
    raw_content: str = Field(..., min_length=10)


class JobResponse(BaseModel):
    id: int
    title: str
    company: str | None
    extracted_skills: list[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
