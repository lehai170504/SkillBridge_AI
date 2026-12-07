from fastapi import FastAPI

from skillbridge_ai.api.v1.jobs import router as jobs_router
from skillbridge_ai.core.config import settings
from skillbridge_ai.core.database import Base, engine
from skillbridge_ai.models import job  # noqa: F401 - Đăng ký model để tạo bảng

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.PROJECT_NAME, version="0.1.0")
app.include_router(jobs_router, prefix="/api/v1")


@app.get("/health")
def health_check():
    return {"status": "ok", "project": settings.PROJECT_NAME}
