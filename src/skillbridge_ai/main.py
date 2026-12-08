from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from skillbridge_ai.api.v1.analyses import router as analyses_router
from skillbridge_ai.api.v1.auth import router as auth_router
from skillbridge_ai.api.v1.interviews import router as interviews_router
from skillbridge_ai.api.v1.jobs import router as jobs_router
from skillbridge_ai.core.config import settings

app = FastAPI(title=settings.PROJECT_NAME, version="0.2.0")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(jobs_router, prefix="/api/v1")
app.include_router(analyses_router, prefix="/api/v1")
app.include_router(interviews_router, prefix="/api/v1")


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"message": f"Welcome to {settings.PROJECT_NAME}", "docs": "/docs"}


@app.get("/health")
def health_check():
    return {"status": "ok", "project": settings.PROJECT_NAME}