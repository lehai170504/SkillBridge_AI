import json

from skillbridge_ai.models.analysis import AnalysisReport
from skillbridge_ai.services.ai_service import AIService


def test_stream_gap_analysis_sse_and_persist_report(client, db_session, monkeypatch):
    def fake_stream(cls, cv_text: str, job):
        yield "Đánh giá: "
        yield "Ứng viên khớp tốt Python và FastAPI."

    monkeypatch.setattr(AIService, "stream_gap_analysis_with_llm", classmethod(fake_stream))

    res_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "stream.user@example.com",
            "full_name": "Stream Tester",
            "password": "StrongPassword123!",
        },
    )
    assert res_reg.status_code == 201

    res_login = client.post(
        "/api/v1/auth/login",
        json={"email": "stream.user@example.com", "password": "StrongPassword123!"},
    )
    assert res_login.status_code == 200
    headers = {"Authorization": f"Bearer {res_login.json()['access_token']}"}

    res_profile = client.put(
        "/api/v1/auth/me/profile",
        json={
            "target_role": "Backend Engineer",
            "experience_years": 2,
            "cv_raw_text": "Skills\nPython, FastAPI, PostgreSQL",
            "skills": ["python", "fastapi"],
        },
        headers=headers,
    )
    assert res_profile.status_code == 200

    res_job = client.post(
        "/api/v1/jobs/",
        json={
            "title": "Python FastAPI Developer",
            "company": "StreamCorp",
            "raw_content": "Require Python, FastAPI, Docker.",
        },
        headers=headers,
    )
    assert res_job.status_code == 201
    job_id = res_job.json()["id"]

    with client.stream(
        "POST",
        f"/api/v1/analyses/jobs/{job_id}/stream",
        headers=headers,
    ) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        body = "".join(response.iter_text())

    events = [
        json.loads(line.removeprefix("data: "))
        for line in body.splitlines()
        if line.startswith("data: ")
    ]
    chunk_events = [e for e in events if e["type"] == "chunk"]
    done_events = [e for e in events if e["type"] == "done"]

    assert [e["content"] for e in chunk_events] == [
        "Đánh giá: ",
        "Ứng viên khớp tốt Python và FastAPI.",
    ]
    assert len(done_events) == 1
    report_id = done_events[0]["report_id"]

    saved_report = db_session.query(AnalysisReport).filter(AnalysisReport.id == report_id).first()
    assert saved_report is not None
    assert saved_report.job_id == job_id
    assert saved_report.summary == "Đánh giá: Ứng viên khớp tốt Python và FastAPI."


def test_stream_gap_analysis_returns_404_for_missing_job(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "stream404@example.com",
            "full_name": "Stream 404",
            "password": "StrongPassword123!",
        },
    )
    res_login = client.post(
        "/api/v1/auth/login",
        json={"email": "stream404@example.com", "password": "StrongPassword123!"},
    )
    headers = {"Authorization": f"Bearer {res_login.json()['access_token']}"}

    res = client.post("/api/v1/analyses/jobs/99999/stream", headers=headers)
    assert res.status_code == 404
