# SkillBridge AI

**An AI-powered career intelligence platform that bridges candidate CVs and target Job Descriptions using Hybrid RAG Search, real-time Gemini SSE streaming, ATS CV tailoring, and an interactive Technical Interviewer.**

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165+-009688?logo=fastapi&logoColor=white)
![PostgreSQL + pgvector](https://img.shields.io/badge/PostgreSQL_16-pgvector-4169E1?logo=postgresql&logoColor=white)
![Gemini AI](https://img.shields.io/badge/Google_Gemini-google--genai-8E75B2?logo=googlegemini&logoColor=white)
![Next.js 16](https://img.shields.io/badge/Next.js-16.5-000000?logo=nextdotjs&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

---

## Problem & Solution

- **The Problem:** IT candidates often struggle to objectively measure how well their CV matches a Job Description (JD), miss critical ATS keywords, or receive generic LLM feedback that hallucinates skills not present in their actual background.
- **The Solution:** **SkillBridge AI** parses and chunks candidate CVs into semantic sections, indexes both CV chunks and JDs with **768-dimension vector embeddings + PostgreSQL `TSVECTOR`**, retrieves the most relevant context via **Hybrid RAG Search (Reciprocal Rank Fusion)**, and delivers structured gap analysis, real-time SSE streaming, truthful ATS CV rewriting (`.docx` export), and gap-targeted technical mock interviews.

---

## Key Engineering Highlights

- **Modular Layered Backend:** Clean separation across `api/v1` (HTTP/Auth/SSE), `services` (business logic & AI orchestration), `models` (SQLAlchemy 2.x ORM), `schemas` (Pydantic v2), and `core` (config, DB, JWT/Argon2 security). See [System Architecture & ERD](docs/ARCHITECTURE.md).
- **Hybrid RAG Search (`pgvector` + `TSVECTOR` + RRF):** Combines HNSW cosine similarity (`<=>`) and GIN-indexed Full-Text Search (`ts_rank`), fused via Reciprocal Rank Fusion (`k=60`) for job similarity search and top-k CV chunk retrieval.
- **Structured LLM Output + Graceful Degradation:** Enforces strict Pydantic `response_schema` with `google-genai`, paired with deterministic heuristic fallbacks across gap analysis, CV tailoring, and interview evaluation when external AI APIs are unavailable.
- **Real-Time Streaming & Document Generation:** Streams Gemini tokens over Server-Sent Events (`POST /api/v1/analyses/jobs/{job_id}/stream`) to a Next.js `ReadableStream` UI and generates formatted A4 Word resumes via `python-docx`.
- **Full-Stack Containerization & Automated CI:** Orchestrates PostgreSQL 16 (`pgvector`), Redis 7, FastAPI (auto-running `alembic upgrade head`), and Next.js in Docker Compose, backed by GitHub Actions CI (`ruff`, `alembic`, `pytest`, `eslint`, `next build`).

---

## Architecture Overview

```mermaid
flowchart LR
    FE["Next.js 16 Frontend<br/>:3000"] -->|"REST JSON / SSE / DOCX<br/>JWT Bearer"| BE["FastAPI Backend<br/>:8000"]
    BE -->|"SQLAlchemy 2.x + pgvector"| DB[("PostgreSQL 16 + pgvector<br/>:5432")]
    BE -->|"REDIS_URL"| RD[("Redis 7<br/>:6379")]
    BE -->|"google-genai SDK"| AI["Google Gemini API<br/>gemini-3.5-flash-lite & text-embedding-004"]
```

For sequence diagrams, database ERD, and engineering trade-offs, read the full **[System Architecture & ERD](docs/ARCHITECTURE.md)**.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.12, `uv`, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2, PyJWT, `pwdlib` (Argon2/bcrypt), `pypdf`, `python-docx` |
| **AI & Vector Search** | `google-genai` (`gemini-3.5-flash-lite`, `text-embedding-004`), `pgvector` (768-dim HNSW), PostgreSQL `TSVECTOR` (GIN), RRF |
| **Frontend** | Next.js 16.5 (App Router, Turbopack), React 19, TypeScript, Tailwind CSS 4, shadcn/ui, TanStack Query, Axios |
| **Database & DevOps** | PostgreSQL 16 (`pgvector/pgvector:pg16`), Redis 7 (`redis:7-alpine`), Docker & Docker Compose, `pytest`, `ruff`, GitHub Actions |

---

## API Endpoints Overview

Base prefix: `/api/v1` (Interactive Swagger UI available at `/docs`).

| Group | Method & Endpoint | Description |
| :--- | :--- | :--- |
| **Auth & Profile** | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` | User registration, JWT login, and current user info |
| | `GET /auth/me/profile`, `PUT /auth/me/profile`, `POST /auth/me/profile/cv-pdf` | Manage profile, extract CV PDF text, and index `cv_chunks` |
| **Jobs & Search** | `POST /jobs/`, `GET /jobs/`, `GET /jobs/{job_id}` | Create and list JDs with auto-extracted skills & embeddings |
| | `GET /jobs/similar` | Hybrid RAG job search (`pgvector` + `ts_rank` + RRF) |
| **Gap Analysis & CV** | `POST /analyses/jobs/{job_id}`, `GET /analyses/jobs/{job_id}` | Run RAG-powered skill gap analysis & fetch history |
| | `POST /analyses/jobs/{job_id}/stream` | Real-time SSE gap analysis stream & DB persistence |
| | `POST /analyses/jobs/{job_id}/tailor-cv`, `POST /analyses/jobs/{job_id}/export-docx` | ATS CV bullet rewriting & A4 `.docx` download |
| **AI Interviewer** | `POST /interviews/jobs/{job_id}/start`, `POST /interviews/{session_id}/answer` | Start 5-question gap-targeted interview & evaluate answers |
| | `GET /interviews/{session_id}`, `GET /interviews/jobs/{job_id}` | Retrieve interview session details & history |
| **Health** | `GET /`, `GET /health` | Service status check |

---

## Quick Start

### 1. Docker Compose (Recommended)

1. **Configure environment variables** from `.env.example` (set `SECRET_KEY`, `GEMINI_API_KEY`, and PostgreSQL credentials):
   ```bash
   cp .env.example .env
   ```
2. **Build and start all services** (`db`, `redis`, `backend`, `frontend` — migrations run automatically on backend startup):
   ```bash
   docker compose up --build -d
   ```
3. **Access the application:**
   - **Frontend UI:** http://localhost:3000
   - **FastAPI Swagger Docs:** http://localhost:8000/docs

### 2. Local Development & Testing

```bash
# Install backend dependencies
uv sync --dev

# Run linter and full test suite (SQLite in-memory + mocked AI)
uv run ruff check src tests
PYTHONPATH=src uv run pytest -v

# Run automated LLM schema & hallucination evaluation
PYTHONPATH=src uv run pytest -v tests/eval_prompts.py
```
