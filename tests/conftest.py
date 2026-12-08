import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from skillbridge_ai.api.deps import get_db
from skillbridge_ai.core.database import Base
from skillbridge_ai.main import app
from skillbridge_ai.services.ai_service import AIService


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session, monkeypatch):
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db

    # Mock các method thật của AIService để test chạy offline/nhanh
    monkeypatch.setattr(
        AIService,
        "embed_text",
        classmethod(lambda cls, text: [0.1] * 768),
    )
    monkeypatch.setattr(
        AIService,
        "generate_gap_analysis_with_llm",
        classmethod(
            lambda cls, *args, **kwargs: {
                "match_score": 82,
                "missing_skills": ["Kubernetes"],
                "strengths": ["FastAPI", "PostgreSQL"],
                "roadmap": ["Practice container orchestration"],
            }
        ),
    )

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()