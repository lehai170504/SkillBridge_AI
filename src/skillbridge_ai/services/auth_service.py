from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from skillbridge_ai.core.security import create_access_token, hash_password, verify_password
from skillbridge_ai.models.user import User, UserProfile
from skillbridge_ai.schemas.user import ProfileUpdate, UserLogin, UserRegister
from skillbridge_ai.services.cv_parser_service import CVParserService


class AuthService:
    @staticmethod
    def register(db: Session, payload: UserRegister) -> User:
        existing = db.query(User).filter(User.email == payload.email).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

        user = User(
            email=payload.email,
            full_name=payload.full_name,
            hashed_password=hash_password(payload.password),
        )
        db.add(user)
        db.flush()

        profile = UserProfile(user_id=user.id, skills=[])
        db.add(profile)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def login(db: Session, payload: UserLogin) -> str:
        user = db.query(User).filter(User.email == payload.email).first()
        if not user or not verify_password(payload.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive",
            )
        return create_access_token(subject=user.id)

    @staticmethod
    def get_or_create_profile(db: Session, user: User) -> UserProfile:
        if user.profile:
            return user.profile
        profile = UserProfile(user_id=user.id, skills=[])
        db.add(profile)
        db.commit()
        db.refresh(profile)
        return profile

    @classmethod
    def update_profile(cls, db: Session, user: User, payload: ProfileUpdate) -> UserProfile:
        profile = cls.get_or_create_profile(db=db, user=user)
        profile.target_role = payload.target_role
        profile.experience_years = payload.experience_years
        profile.cv_raw_text = payload.cv_raw_text
        profile.skills = payload.skills
        db.commit()
        db.refresh(profile)
        CVParserService.index_cv_chunks(
            db=db,
            user=user,
            cv_text=profile.cv_raw_text,
            skills=profile.skills,
        )
        return profile