FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_SYSTEM_PYTHON=1 \
    PYTHONPATH=src

WORKDIR /app

# Cài uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Cài dependencies trước để tận dụng Docker layer cache
COPY pyproject.toml uv.lock ./
RUN uv pip install --no-cache -r pyproject.toml

# Copy mã nguồn và migration
COPY alembic.ini ./
COPY alembic ./alembic
COPY src ./src

EXPOSE 8000

# Chạy migration tự động rồi khởi động FastAPI
CMD ["sh", "-c", "alembic upgrade head && uvicorn skillbridge_ai.main:app --host 0.0.0.0 --port 8000"]