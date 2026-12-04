import logging
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, declarative_base, sessionmaker
from sqlalchemy.types import JSON, TypeDecorator

from app.config import settings

logger = logging.getLogger(__name__)


# Conditional Vector type support
class VectorType(TypeDecorator):
    """
    Polymorphic Vector Type:
    - On PostgreSQL: maps to pgvector.sqlalchemy.Vector(dim)
    - On SQLite / other: maps to JSON array of floats for offline/testing compatibility
    """

    impl = JSON
    cache_ok = True

    def __init__(self, dim: int = 384, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.dim = dim

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            try:
                from pgvector.sqlalchemy import Vector

                return dialect.type_descriptor(Vector(self.dim))
            except ImportError:
                return dialect.type_descriptor(JSON())
        return dialect.type_descriptor(JSON())

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if hasattr(value, "tolist"):
            value = value.tolist()
        return list(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return list(value)


# Create Engine
is_sqlite = settings.DATABASE_URL.startswith("sqlite")
connect_args = {"check_same_thread": False} if is_sqlite else {}

engine = create_engine(settings.DATABASE_URL, echo=False, connect_args=connect_args, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """FastAPI database dependency."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables and register pgvector extension if on Postgres."""
    if not is_sqlite:
        try:
            with engine.connect() as conn:
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                conn.commit()
        except Exception as e:
            logger.warning(f"Could not enable pgvector extension (might already exist or non-superuser): {e}")

    Base.metadata.create_all(bind=engine)
    # Lightweight additive migration for installations created before call tracing.
    # Keep this idempotent until the project adopts versioned Alembic migrations.
    from sqlalchemy import inspect

    columns = {column["name"] for column in inspect(engine).get_columns("llm_call")}
    with engine.begin() as connection:
        if "trace_id" not in columns:
            connection.execute(text("ALTER TABLE llm_call ADD COLUMN trace_id VARCHAR(36)"))
        if "session_id" not in columns:
            connection.execute(text("ALTER TABLE llm_call ADD COLUMN session_id VARCHAR(36)"))
        if "fallback" not in columns:
            connection.execute(text("ALTER TABLE llm_call ADD COLUMN fallback INTEGER NOT NULL DEFAULT 0"))
    project_columns = {column["name"] for column in inspect(engine).get_columns("project")}
    with engine.begin() as connection:
        if "repository_path" not in project_columns:
            connection.execute(text("ALTER TABLE project ADD COLUMN repository_path VARCHAR(2048)"))
        if "report_path" not in project_columns:
            connection.execute(text("ALTER TABLE project ADD COLUMN report_path VARCHAR(2048)"))
        if "owner_id" not in project_columns:
            connection.execute(text("ALTER TABLE project ADD COLUMN owner_id VARCHAR(36)"))
        if "version_group_id" not in project_columns:
            connection.execute(text("ALTER TABLE project ADD COLUMN version_group_id VARCHAR(36)"))
    turn_columns = {column["name"] for column in inspect(engine).get_columns("turn")}
    if "needs_review" not in turn_columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE turn ADD COLUMN needs_review BOOLEAN NOT NULL DEFAULT FALSE"))
    session_columns = {column["name"] for column in inspect(engine).get_columns("session")}
    if "time_limit_seconds" not in session_columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE session ADD COLUMN time_limit_seconds INTEGER"))
