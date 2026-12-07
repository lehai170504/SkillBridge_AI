from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProfileUpdate(BaseModel):
    target_role: str | None = Field(None, max_length=255)
    experience_years: int = Field(0, ge=0, le=50)
    cv_raw_text: str | None = None
    skills: list[str] | dict[str, Any] = Field(default_factory=list)


class ProfileResponse(BaseModel):
    id: int
    user_id: int
    target_role: str | None
    experience_years: int
    cv_raw_text: str | None
    skills: list[str] | dict[str, Any]
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)