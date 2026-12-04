import hmac
import logging
import math
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api import auth, projects, results, sessions
from app.config import settings
from app.db import get_db, init_db
from app.llm.logging import current_session_id
from app.models import LLMCall, Project, Question, ReviewQueueItem, SessionModel, Turn
from app.schemas import HealthResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("vivaprep")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB schema on startup
    logger.info("Initializing VivaPrep database schema...")
    try:
        init_db()
        logger.info("Database schema initialized successfully.")
    except Exception as e:
        logger.error(f"Error during database initialization: {e}")
    yield
    logger.info("Shutting down VivaPrep...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="VivaPrep: Autonomous Viva Preparation System for Implementation Understanding",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.CORS_ORIGINS.split(",") if origin.strip()],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(projects.router)
app.include_router(auth.router)
app.include_router(sessions.router)
app.include_router(results.router)


@app.middleware("http")
async def attach_session_trace(request: Request, call_next):
    parts = request.url.path.strip("/").split("/")
    token = current_session_id.set(parts[1] if len(parts) > 1 and parts[0] == "sessions" else None)
    try:
        return await call_next(request)
    finally:
        current_session_id.reset(token)


@app.get("/admin/observability", tags=["admin"])
def observability_summary(db: Session = Depends(get_db), authorization: str = Header(default="")):
    """Aggregate recorded model calls without exposing prompts, answers, or credentials."""
    if not settings.ADMIN_TOKEN:
        if settings.ENVIRONMENT == "production":
            raise HTTPException(status_code=503, detail="Admin access is not configured")
    elif not hmac.compare_digest(authorization, f"Bearer {settings.ADMIN_TOKEN}"):
        raise HTTPException(status_code=401, detail="Admin authorization required")
    groups = {}
    for call in db.query(LLMCall).order_by(LLMCall.created_at.asc()).all():
        groups.setdefault(call.purpose, []).append(call)

    def percentile(values, p):
        ordered = sorted(values)
        return ordered[min(len(ordered) - 1, math.ceil(p * len(ordered)) - 1)]

    return {
        "purposes": {
            purpose: {
                "count": len(calls),
                "median_latency_ms": percentile([c.latency_ms for c in calls], 0.5),
                "p95_latency_ms": percentile([c.latency_ms for c in calls], 0.95),
                "cost_usd": round(sum(c.cost_usd for c in calls), 6),
                "error_rate": sum(bool(c.error) for c in calls) / len(calls),
                "fallback_rate": sum(bool(c.fallback) for c in calls) / len(calls),
                "models": sorted({c.model for c in calls}),
                "prompt_versions": sorted({c.prompt_version for c in calls}),
            }
            for purpose, calls in groups.items()
        },
        "call_count": sum(len(calls) for calls in groups.values()),
    }


def _require_admin(authorization: str) -> None:
    if not settings.ADMIN_TOKEN:
        raise HTTPException(status_code=503, detail="Admin access is not configured")
    if not hmac.compare_digest(authorization, f"Bearer {settings.ADMIN_TOKEN}"):
        raise HTTPException(status_code=401, detail="Admin authorization required")


@app.get("/admin/review-queue", tags=["admin"])
def list_review_queue(db: Session = Depends(get_db), authorization: str = Header(default="")):
    _require_admin(authorization)
    rows = (
        db.query(ReviewQueueItem, Turn, Question, SessionModel, Project)
        .join(Turn, ReviewQueueItem.turn_id == Turn.id)
        .join(Question, Turn.question_id == Question.id)
        .join(SessionModel, ReviewQueueItem.session_id == SessionModel.id)
        .join(Project, SessionModel.project_id == Project.id)
        .order_by(ReviewQueueItem.created_at.desc())
        .all()
    )
    return {
        "items": [
            {
                "id": item.id,
                "status": item.status,
                "reason": item.reason,
                "created_at": item.created_at,
                "project_name": project.name,
                "question": question.text,
                "feedback": (turn.feedback or {}).get("summary", ""),
                "score": turn.score,
            }
            for item, turn, question, session, project in rows
        ]
    }


@app.post("/admin/review-queue/{item_id}/resolve", tags=["admin"])
def resolve_review_item(item_id: str, db: Session = Depends(get_db), authorization: str = Header(default="")):
    _require_admin(authorization)
    item = db.query(ReviewQueueItem).filter(ReviewQueueItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Review item not found")
    item.status = "resolved"
    db.commit()
    return {"id": item.id, "status": item.status}


@app.get("/health", response_model=HealthResponse, tags=["system"])
def health_check(db: Session = Depends(get_db)):
    """Health check verifying database connectivity and service status."""
    db_status = "connected"
    try:
        db.execute(text("SELECT 1"))
    except Exception as e:
        logger.warning(f"Database health check failed: {e}")
        db_status = f"unhealthy: {str(e)[:50]}"

    return HealthResponse(status="ok", version=settings.VERSION, database=db_status)
