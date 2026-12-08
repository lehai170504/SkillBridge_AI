from io import BytesIO

from docx import Document

from skillbridge_ai.schemas.analysis import TailoredBulletItem, TailoredCVResponse
from skillbridge_ai.services.ai_service import AIService


def test_tailor_cv_and_export_docx(client, monkeypatch):
    def fake_tailor(cls, cv_text: str, job) -> TailoredCVResponse:
        return TailoredCVResponse(
            tailored_summary=(
                "Backend Python & FastAPI engineer experienced in PostgreSQL and Docker."
            ),
            rewritten_bullets=[
                TailoredBulletItem(
                    original_text="Built APIs with Python.",
                    improved_text=(
                        "Designed and built scalable REST APIs using Python, FastAPI, "
                        "and PostgreSQL."
                    ),
                    reason="Chuẩn hóa từ khóa FastAPI và PostgreSQL khớp trực tiếp với JD.",
                    matched_keywords=["Python", "FastAPI", "PostgreSQL"],
                )
            ],
            ats_optimization_tips=[
                "Đặt từ khóa FastAPI và Docker ở phần Skills đầu CV.",
            ],
        )

    monkeypatch.setattr(AIService, "generate_tailored_cv", classmethod(fake_tailor))

    res_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "tailor.user@example.com",
            "full_name": "Tailor Tester",
            "password": "StrongPassword123!",
        },
    )
    assert res_reg.status_code == 201

    res_login = client.post(
        "/api/v1/auth/login",
        json={"email": "tailor.user@example.com", "password": "StrongPassword123!"},
    )
    assert res_login.status_code == 200
    headers = {"Authorization": f"Bearer {res_login.json()['access_token']}"}

    res_profile = client.put(
        "/api/v1/auth/me/profile",
        json={
            "target_role": "Backend Engineer",
            "experience_years": 3,
            "cv_raw_text": "Experience\nBuilt APIs with Python and PostgreSQL.",
            "skills": ["python", "fastapi", "postgresql"],
        },
        headers=headers,
    )
    assert res_profile.status_code == 200

    res_job = client.post(
        "/api/v1/jobs/",
        json={
            "title": "Senior FastAPI Engineer",
            "company": "SkillBridge",
            "raw_content": "Looking for Python, FastAPI, PostgreSQL, and Docker.",
        },
        headers=headers,
    )
    assert res_job.status_code == 201
    job_id = res_job.json()["id"]

    res_tailor = client.post(f"/api/v1/analyses/jobs/{job_id}/tailor-cv", headers=headers)
    assert res_tailor.status_code == 200
    data = res_tailor.json()
    assert "FastAPI" in data["tailored_summary"]
    assert len(data["rewritten_bullets"]) == 1
    assert data["rewritten_bullets"][0]["matched_keywords"] == [
        "Python",
        "FastAPI",
        "PostgreSQL",
    ]

    res_docx = client.post(
        f"/api/v1/analyses/jobs/{job_id}/export-docx",
        json=data,
        headers=headers,
    )
    assert res_docx.status_code == 200
    assert (
        res_docx.headers["content-type"]
        == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    assert f"tailored-cv-job-{job_id}.docx" in res_docx.headers["content-disposition"]

    doc = Document(BytesIO(res_docx.content))
    full_doc_text = "\n".join(p.text for p in doc.paragraphs)
    assert "Tailor Tester" in full_doc_text
    assert "Senior FastAPI Engineer" in full_doc_text
    assert "Designed and built scalable REST APIs" in full_doc_text
