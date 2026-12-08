from skillbridge_ai.schemas.interview import InterviewAnswerEvaluation, InterviewQuestion
from skillbridge_ai.services.ai_service import AIService


def test_interview_start_and_submit_answers_flow(client, monkeypatch):
    def fake_questions(cls, job, missing_skills, cv_text):
        return [
            InterviewQuestion(
                index=i,
                skill=missing_skills[0] if missing_skills else "kubernetes",
                question=f"Câu hỏi kỹ thuật số {i + 1} về triển khai hệ thống?",
                difficulty="intermediate" if i < 3 else "senior",
            )
            for i in range(5)
        ]

    def fake_eval(cls, job, question, skill, candidate_answer):
        return InterviewAnswerEvaluation(
            score=8.0,
            missing_points=["Cần nêu rõ cơ chế healthcheck và rollback."],
            senior_sample_answer="Ở mức Senior cần cấu hình readinessProbe và canary rollout.",
            feedback="Trả lời đúng trọng tâm, có thể bổ sung thêm metric.",
        )

    monkeypatch.setattr(
        AIService, "generate_interview_questions", classmethod(fake_questions)
    )
    monkeypatch.setattr(
        AIService, "evaluate_interview_answer", classmethod(fake_eval)
    )

    client.post(
        "/api/v1/auth/register",
        json={
            "email": "interview.user@example.com",
            "full_name": "Interview Tester",
            "password": "StrongPassword123!",
        },
    )
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "interview.user@example.com", "password": "StrongPassword123!"},
    )
    headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

    client.put(
        "/api/v1/auth/me/profile",
        json={
            "target_role": "Backend Engineer",
            "experience_years": 2,
            "cv_raw_text": "Skills\nPython, FastAPI",
            "skills": ["python", "fastapi"],
        },
        headers=headers,
    )
    job_res = client.post(
        "/api/v1/jobs/",
        json={
            "title": "Senior Backend Engineer",
            "company": "SkillBridge",
            "raw_content": "Need Python, FastAPI, Kubernetes, Docker.",
        },
        headers=headers,
    )
    job_id = job_res.json()["id"]

    start_res = client.post(f"/api/v1/interviews/jobs/{job_id}/start", headers=headers)
    assert start_res.status_code == 201
    session = start_res.json()
    session_id = session["id"]
    assert session["status"] == "in_progress"
    assert len(session["questions_json"]) == 5
    assert session["transcript_json"] == []

    for idx in range(5):
        ans_res = client.post(
            f"/api/v1/interviews/{session_id}/answer",
            json={
                "question_index": idx,
                "answer": (
                    "Tôi dùng readinessProbe và horizontal pod autoscaler "
                    "để đảm bảo độ ổn định."
                ),
            },
            headers=headers,
        )
        assert ans_res.status_code == 200
        updated = ans_res.json()
        assert len(updated["transcript_json"]) == idx + 1
        assert updated["transcript_json"][idx]["score"] == 8.0

    assert updated["status"] == "completed"
    assert updated["overall_score"] == 8.0
    assert updated["feedback"] is not None
