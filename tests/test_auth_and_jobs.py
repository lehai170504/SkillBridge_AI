from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from skillbridge_ai.core.database import Base, get_db
from skillbridge_ai.main import app

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def test_register_login_and_create_job():
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "hai.test@example.com",
            "full_name": "Le Hoang Hai",
            "password": "StrongPassword123",
        },
    )
    assert reg_res.status_code == 201

    login_res = client.post(
        "/api/v1/auth/login",
        json={
            "email": "hai.test@example.com",
            "password": "StrongPassword123",
        },
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    job_res = client.post(
        "/api/v1/jobs/",
        json={
            "title": "Junior Python Backend",
            "company": "SkillBridge",
            "raw_content": "Yêu cầu Python, FastAPI, PostgreSQL và Docker.",
        },
        headers=headers,
    )
    assert job_res.status_code == 201
    data = job_res.json()
    assert "python" in data["extracted_skills"]
    assert "fastapi" in data["extracted_skills"]