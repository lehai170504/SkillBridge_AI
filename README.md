# SkillBridge AI

AI-powered CV gap analysis, semantic job matching, and weekly upskilling roadmap platform built with **FastAPI**, **PostgreSQL 16 (`pgvector`)**, **Google Gemini**, and **Next.js**.

## Key Features

- **Authentication & Candidate Profile:** JWT auth, profile skill management, and CV PDF text extraction (`pypdf`).
- **Job Descriptions & Semantic Search:** Store job descriptions with 768-dimension vector embeddings (`pgvector`) for similarity search.
- **Structured AI Gap Analysis:** Compare candidate CV against a target JD using Gemini structured output to identify matched skills, skill gaps, and a week-by-week learning roadmap.

## Tech Stack

- **Backend:** Python 3.12, `uv`, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic, PyJWT, `pwdlib`, `google-genai`, `pgvector`
- **Frontend:** Next.js (App Router), TypeScript, Tailwind CSS, shadcn/ui, TanStack Query, Axios
- **Database & DevOps:** PostgreSQL 16 (`pgvector`), Docker & Docker Compose, `pytest`, `ruff`, GitHub Actions

## Quick Start with Docker Compose

1. Create `.env` from `.env.example` and set your `SECRET_KEY` and `GEMINI_API_KEY`:
   ```bash
   cp .env.example .env