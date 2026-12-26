from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.auth import router as auth_router
from app.api.workflows import router as workflows_router
from app.core.config import settings
from app.db.session import get_db

from app.api.webhooks import router as webhooks_router

from app.api.analytics import router as analytics_router

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title=settings.APP_NAME,
    description="All-in-One Automation Platform",
    version=settings.APP_VERSION,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-RateLimit-Limit", "X-RateLimit-Remaining", "Retry-After"],
)

app.include_router(auth_router)
app.include_router(workflows_router)
app.include_router(webhooks_router)
app.include_router(analytics_router)

@app.get("/")
async def root():
    return {
        "message": "Welcome to FlowForge API",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/api/v1/health")
async def health_check():
    return {
        "status": "healthy",
        "application": settings.APP_NAME,
    }


@app.get("/api/v1/health/db")
async def database_health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "status": "healthy",
        "database": "connected",
    }