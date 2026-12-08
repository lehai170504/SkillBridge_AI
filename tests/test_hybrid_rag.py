import pytest

from skillbridge_ai.models.cv_chunk import CVChunk
from skillbridge_ai.schemas.analysis import RoadmapStep, SkillGapAnalysisResult
from skillbridge_ai.services.ai_service import AIService
from skillbridge_ai.services.cv_parser_service import CVParserService


def _make_vector(primary_idx: int, secondary_idx: int | None = None) -> list[float]:
    vec = [0.0] * 768
    vec[primary_idx] = 1.0
    if secondary_idx is not None:
        vec[secondary_idx] = 0.5
    return vec


def test_chunk_cv_text_splits_standard_sections():
    sample_cv = (
        "Summary\nBackend engineer with 3 years of Python experience.\n\n"
        "Skills\nPython, FastAPI, PostgreSQL, Docker\n\n"
        "Experience\nBuilt scalable REST APIs at Acme Corp.\n\n"
        "Projects\nSkillBridge AI: RAG career mentor.\n\n"
        "Education\nB.Sc. Computer Science"
    )
    chunks = CVParserService.chunk_cv_text(sample_cv)
    section_types = [section for section, _ in chunks]

    assert section_types == ["summary", "skills", "experience", "projects", "education"]
    assert "FastAPI" in chunks[1][1]
    assert "Acme Corp" in chunks[2][1]


def test_reciprocal_rank_fusion_combines_rankings():
    semantic_ids = [10, 20, 30]
    keyword_ids = [20, 30, 40]
    fused = AIService.reciprocal_rank_fusion(semantic_ids, keyword_ids, k=60)

    # 20 is rank 2 in semantic + rank 1 in keyword -> highest RRF score
    assert fused[0] == 20
    assert set(fused) == {10, 20, 30, 40}


def test_profile_update_indexes_cv_chunks_and_hybrid_search_ranks_jobs(
    client, db_session, monkeypatch
):
    def fake_embed_text(cls, text: str) -> list[float]:
        lowered = text.lower()
        if "kubernetes" in lowered or "devops" in lowered:
            return _make_vector(0)
        if "fastapi" in lowered or "python" in lowered:
            return _make_vector(1)
        return _make_vector(2)

    monkeypatch.setattr(AIService, "embed_text", classmethod(fake_embed_text))

    # 1. Register & login
    res_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "rag.user@example.com",
            "full_name": "RAG Tester",
            "password": "StrongPassword123!",
        },
    )
    assert res_reg.status_code == 201

    res_login = client.post(
        "/api/v1/auth/login",
        json={"email": "rag.user@example.com", "password": "StrongPassword123!"},
    )
    assert res_login.status_code == 200
    headers = {"Authorization": f"Bearer {res_login.json()['access_token']}"}

    # 2. Update profile with structured CV -> verify cv_chunks created
    cv_text = (
        "Summary\nSoftware engineer focused on backend systems.\n\n"
        "Skills\nPython, FastAPI, PostgreSQL, Docker\n\n"
        "Experience\nDeveloped high-throughput FastAPI microservices.\n\n"
        "Projects\nHybrid RAG search engine using pgvector.\n\n"
        "Education\nUniversity of Engineering and Technology"
    )
    res_profile = client.put(
        "/api/v1/auth/me/profile",
        json={
            "target_role": "Backend Engineer",
            "experience_years": 3,
            "cv_raw_text": cv_text,
            "skills": ["python", "fastapi", "postgresql"],
        },
        headers=headers,
    )
    assert res_profile.status_code == 200

    chunks = db_session.query(CVChunk).all()
    assert len(chunks) == 5
    assert {c.section_type for c in chunks} == {
        "summary",
        "skills",
        "experience",
        "projects",
        "education",
    }
    assert all(c.embedding is not None and len(c.embedding) == 768 for c in chunks)
    assert all(c.search_vector is not None for c in chunks)

    # 3. Create 3 jobs and verify GET /api/v1/jobs/similar ranks via Hybrid Search (RRF)
    client.post(
        "/api/v1/jobs/",
        json={
            "title": "Frontend React Developer",
            "company": "WebCorp",
            "raw_content": "Looking for React, CSS, and Figma experience.",
        },
        headers=headers,
    )
    res_py = client.post(
        "/api/v1/jobs/",
        json={
            "title": "Senior FastAPI Python Engineer",
            "company": "AI Labs",
            "raw_content": "Build RAG pipelines with Python, FastAPI, and PostgreSQL.",
        },
        headers=headers,
    )
    client.post(
        "/api/v1/jobs/",
        json={
            "title": "DevOps Kubernetes Engineer",
            "company": "CloudOps",
            "raw_content": "Manage Kubernetes clusters and Terraform pipelines.",
        },
        headers=headers,
    )
    py_job_id = res_py.json()["id"]

    res_similar = client.get(
        "/api/v1/jobs/similar",
        params={"q": "Python FastAPI RAG", "limit": 3},
        headers=headers,
    )
    assert res_similar.status_code == 200
    similar_jobs = res_similar.json()
    assert len(similar_jobs) == 3
    assert similar_jobs[0]["id"] == py_job_id

    # 4. Run Gap Analysis and verify top-k cv_chunks are retrieved as LLM context
    captured_contexts: list[str] = []

    def fake_gap_llm(cls, cv_text: str, job) -> SkillGapAnalysisResult:
        captured_contexts.append(cv_text)
        return SkillGapAnalysisResult(
            match_score=88.0,
            summary="Strong Python & FastAPI match.",
            matched_skills=["python", "fastapi", "postgresql"],
            missing_gaps=[],
            study_roadmap=[
                RoadmapStep(
                    week=1,
                    topic="Advanced pgvector tuning",
                    action_items=["Benchmark HNSW ef_search"],
                )
            ],
        )

    monkeypatch.setattr(
        AIService, "generate_gap_analysis_with_llm", classmethod(fake_gap_llm)
    )

    res_analysis = client.post(f"/api/v1/analyses/jobs/{py_job_id}", headers=headers)
    assert res_analysis.status_code in (200, 201)
    assert res_analysis.json()["match_score"] == pytest.approx(88.0)
    assert len(captured_contexts) == 1
    assert "[SKILLS]" in captured_contexts[0] or "[EXPERIENCE]" in captured_contexts[0]
