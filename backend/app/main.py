import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api import projects, results, sessions
from app.config import settings
from app.db import get_db, init_db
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
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(projects.router)
app.include_router(sessions.router)
app.include_router(results.router)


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
