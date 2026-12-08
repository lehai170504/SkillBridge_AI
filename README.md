# SkillBridge AI

AI-powered CV gap analysis, Hybrid RAG job matching, ATS CV tailoring, real-time SSE streaming, and AI Technical Interviewer platform built with **FastAPI**, **PostgreSQL 16 (`pgvector`)**, **Redis**, **Google Gemini**, and **Next.js**.

## Architecture & Data Flow

```mermaid
flowchart LR
    CV["CV PDF / Profile Update"] --> Chunk["CV Chunking & Indexing<br/>(cv_chunks + 768-dim Vector + TSVECTOR)"]
    JD["Job Description"] --> Hybrid["Hybrid RAG Search<br/>(pgvector Cosine <=> + ts_rank + RRF)"]
    Chunk --> Hybrid
    Hybrid --> Gap["Gap Analysis & SSE Stream<br/>(POST /analyses/jobs/{id}/stream)"]
    Gap --> Tailor["Tailored CV & ATS Diff<br/>(POST /analyses/jobs/{id}/tailor-cv & .docx)"]
    Gap --> Interview["AI Technical Interviewer<br/>(5 Gap-Targeted Questions & Scoring)"]
```

## Key Features

- **Authentication & CV Chunking:** JWT auth, CV PDF text extraction (`pypdf`), automatic semantic section chunking (`summary`, `skills`, `experience`, `projects`, `education`) into `cv_chunks`.
- **Hybrid RAG Search (RRF):** Combines `pgvector` HNSW cosine similarity (`<=>`) and PostgreSQL GIN Full-Text Search (`ts_rank` on `tsvector`) fused via Reciprocal Rank Fusion (`k=60`) for job similarity and top-k CV context retrieval.
- **Real-Time SSE Streaming Gap Analysis:** Streams Gemini gap analysis tokens via `POST /api/v1/analyses/jobs/{job_id}/stream` and persists the completed report to `analysis_reports`.
- **Tailored CV & Word Export (`.docx`):** Rewrites CV experience/project bullets strictly grounded in the original CV for ATS optimization, renders a side-by-side Before → After diff view, and exports a clean A4 `.docx` via `python-docx`.
- **AI Technical Interviewer & LLM Evaluation:** Generates 5 practical technical questions targeting `missing_gaps`, scores candidate answers (1–10) with senior sample answers, and includes automated JSON schema + hallucination-rate evaluation (`tests/eval_prompts.py`).

## Tech Stack

- **Backend:** Python 3.12, `uv`, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic, PyJWT, `pwdlib`, `google-genai`, `pgvector`, `python-docx`
- **Frontend:** Next.js (App Router), TypeScript, Tailwind CSS, shadcn/ui, TanStack Query, Axios
- **Database & DevOps:** PostgreSQL 16 (`pgvector`), Redis 7, Docker & Docker Compose, `pytest`, `ruff`, GitHub Actions

## Quick Start with Docker Compose

1. Create `.env` from `.env.example` and set your `SECRET_KEY` and `GEMINI_API_KEY`:
   ```bash
   cp .env.example .env
   ```
2. Build and start all services (`db`, `redis`, `backend`, `frontend`):
   ```bash
   docker compose up --build -d
   ```
3. Run database migrations:
   ```bash
   docker compose exec backend uv run alembic upgrade head
   ```

## Local Testing & LLM Evaluation

```bash
uv run ruff check src tests
PYTHONPATH=src uv run pytest -v
PYTHONPATH=src uv run pytest -v tests/eval_prompts.py
```

   ```
2. Build and start all services (`db`, `redis`, `backend`, `frontend`):
   ```bash
   docker compose up --build -d
   ```
3. Run database migrations:
   ```bash
   docker compose exec backend uv run alembic upgrade head
   ```

## Local Testing & LLM Evaluation

```bash
uv run ruff check src tests
PYTHONPATH=src uv run pytest -v
PYTHONPATH=src uv run pytest -v tests/eval_prompts.py
```