from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from skillbridge_ai.api.deps import get_current_user
from skillbridge_ai.core.database import get_db
from skillbridge_ai.models.user import User
from skillbridge_ai.schemas.user import (
    ProfileResponse,
    ProfileUpdate,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)
from skillbridge_ai.services.auth_service import AuthService
from skillbridge_ai.services.cv_parser_service import CVParserService
from skillbridge_ai.services.job_service import JobService

router = APIRouter(prefix="/auth", tags=["Auth & Profile"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    return AuthService.register(db=db, payload=payload)


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    token = AuthService.login(db=db, payload=payload)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserResponse)
def read_current_user(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/me/profile", response_model=ProfileResponse)
def read_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return AuthService.get_or_create_profile(db=db, user=current_user)


@router.put("/me/profile", response_model=ProfileResponse)
def update_my_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return AuthService.update_profile(db=db, user=current_user, payload=payload)

@router.post("/me/profile/cv-pdf", response_model=ProfileResponse)
async def upload_cv_pdf(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are supported",
        )
    content = await file.read()
    extracted_text = CVParserService.extract_text_from_pdf(content)
    profile = AuthService.get_or_create_profile(db=db, user=current_user)
    profile.cv_raw_text = extracted_text
    profile.skills = JobService.extract_basic_skills(extracted_text)
    db.commit()
    db.refresh(profile)
    CVParserService.index_cv_chunks(
        db=db,
        user=current_user,
        cv_text=profile.cv_raw_text,
        skills=profile.skills,
    )
    return profile