import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.db import Base, VectorType


def generate_uuid() -> str:
    return str(uuid.uuid4())


class Project(Base):
    __tablename__ = "project"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    repo_url = Column(String(1024), nullable=False)
    commit_sha = Column(String(64), nullable=False)
    report_filename = Column(String(255), nullable=True)
    status = Column(String(50), nullable=False, default="pending")  # pending, ingesting, ready, failed
    repository_path = Column(String(2048), nullable=True)
    report_path = Column(String(2048), nullable=True)
    owner_id = Column(String(36), ForeignKey("user.id", ondelete="CASCADE"), nullable=True, index=True)
    version_group_id = Column(String(36), nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    code_units = relationship("CodeUnit", back_populates="project", cascade="all, delete-orphan")
    edges = relationship("Edge", back_populates="project", cascade="all, delete-orphan")
    report_chunks = relationship("ReportChunk", back_populates="project", cascade="all, delete-orphan")
    report_claims = relationship("ReportClaim", cascade="all, delete-orphan")
    sessions = relationship("SessionModel", back_populates="project", cascade="all, delete-orphan")
    owner = relationship("User", back_populates="projects")


class User(Base):
    __tablename__ = "user"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    email = Column(String(320), nullable=False, unique=True, index=True)
    password_hash = Column(String(256), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    projects = relationship("Project", back_populates="owner", cascade="all, delete-orphan")
    github_credential = relationship(
        "UserGitHubCredential", back_populates="user", cascade="all, delete-orphan", uselist=False
    )


class UserGitHubCredential(Base):
    __tablename__ = "user_github_credential"

    user_id = Column(String(36), ForeignKey("user.id", ondelete="CASCADE"), primary_key=True)
    encrypted_token = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    user = relationship("User", back_populates="github_credential")


class CodeUnit(Base):
    __tablename__ = "code_unit"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("project.id", ondelete="CASCADE"), nullable=False)
    file_path = Column(String(1024), nullable=False)
    name = Column(String(255), nullable=False)
    qualified_name = Column(String(512), nullable=False)
    kind = Column(String(50), nullable=False)  # function, method, class, module
    start_line = Column(Integer, nullable=False)
    end_line = Column(Integer, nullable=False)
    source = Column(Text, nullable=False)
    docstring = Column(Text, nullable=True)
    embedding = Column(VectorType(384), nullable=True)

    # Relationships
    project = relationship("Project", back_populates="code_units")
    outgoing_edges = relationship(
        "Edge",
        foreign_keys="[Edge.src_unit_id]",
        back_populates="src_unit",
        cascade="all, delete-orphan",
    )
    incoming_edges = relationship("Edge", foreign_keys="[Edge.dst_unit_id]", back_populates="dst_unit")

    __table_args__ = (
        Index("idx_code_unit_project", "project_id"),
        Index("idx_code_unit_file", "project_id", "file_path"),
        Index("idx_code_unit_name", "project_id", "name"),
    )


class Edge(Base):
    __tablename__ = "edge"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("project.id", ondelete="CASCADE"), nullable=False)
    src_unit_id = Column(String(36), ForeignKey("code_unit.id", ondelete="CASCADE"), nullable=False)
    dst_unit_id = Column(String(36), ForeignKey("code_unit.id", ondelete="SET NULL"), nullable=True)
    dst_name = Column(String(255), nullable=False)
    kind = Column(String(50), nullable=False)  # calls, imports

    # Relationships
    project = relationship("Project", back_populates="edges")
    src_unit = relationship("CodeUnit", foreign_keys=[src_unit_id], back_populates="outgoing_edges")
    dst_unit = relationship("CodeUnit", foreign_keys=[dst_unit_id], back_populates="incoming_edges")

    __table_args__ = (
        Index("idx_edge_src", "src_unit_id"),
        Index("idx_edge_dst", "dst_unit_id"),
    )


class ReportChunk(Base):
    __tablename__ = "report_chunk"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("project.id", ondelete="CASCADE"), nullable=False)
    section = Column(String(255), nullable=False)
    page = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    embedding = Column(VectorType(384), nullable=True)

    # Relationships
    project = relationship("Project", back_populates="report_chunks")

    __table_args__ = (Index("idx_report_chunk_project", "project_id"),)


class ReportClaim(Base):
    __tablename__ = "report_claim"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("project.id", ondelete="CASCADE"), nullable=False, index=True)
    report_chunk_id = Column(String(36), ForeignKey("report_chunk.id", ondelete="SET NULL"), nullable=True)
    commit_sha = Column(String(64), nullable=False)
    claim = Column(Text, nullable=False)
    kind = Column(String(32), nullable=False)
    value = Column(String(512), nullable=False)
    status = Column(String(32), nullable=False)
    evidence = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class MutationChallenge(Base):
    __tablename__ = "mutation_challenge"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("project.id", ondelete="CASCADE"), nullable=False, index=True)
    unit_id = Column(String(36), ForeignKey("code_unit.id", ondelete="CASCADE"), nullable=False)
    owner_id = Column(String(36), ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    original_hash = Column(String(64), nullable=False)
    mutated_source = Column(Text, nullable=False)
    mutation_type = Column(String(32), nullable=False)
    correct_option = Column(String(32), nullable=False)
    answer = Column(String(32), nullable=True)
    is_correct = Column(Boolean, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    answered_at = Column(DateTime, nullable=True)


class SessionModel(Base):
    """viva session model ('session' table)."""

    __tablename__ = "session"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("project.id", ondelete="CASCADE"), nullable=False)
    difficulty = Column(String(50), nullable=False, default="intermediate")
    focus_categories = Column(JSON, nullable=False, default=list)  # list of str
    max_questions = Column(Integer, nullable=False, default=6)
    status = Column(String(50), nullable=False, default="in_progress")  # in_progress, completed
    time_limit_seconds = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    project = relationship("Project", back_populates="sessions")
    questions = relationship("Question", back_populates="session", cascade="all, delete-orphan")
    turns = relationship("Turn", back_populates="session", cascade="all, delete-orphan")
    review_items = relationship("ReviewQueueItem", back_populates="session", cascade="all, delete-orphan")


class Question(Base):
    __tablename__ = "question"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    session_id = Column(String(36), ForeignKey("session.id", ondelete="CASCADE"), nullable=False)
    topic_id = Column(String(36), nullable=True)  # target code_unit id or topic reference
    category = Column(String(100), nullable=False)
    difficulty = Column(String(50), nullable=False)
    text = Column(Text, nullable=False)
    evidence_unit_ids = Column(JSON, nullable=False, default=list)  # list of str
    report_chunk_ids = Column(JSON, nullable=False, default=list)  # list of str
    key_points = Column(JSON, nullable=False, default=list)  # list of str / dict
    prompt_version = Column(String(50), nullable=False)
    model = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    session = relationship("SessionModel", back_populates="questions")
    turns = relationship("Turn", back_populates="question")


class Turn(Base):
    __tablename__ = "turn"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    session_id = Column(String(36), ForeignKey("session.id", ondelete="CASCADE"), nullable=False)
    question_id = Column(String(36), ForeignKey("question.id", ondelete="CASCADE"), nullable=False)
    parent_turn_id = Column(String(36), ForeignKey("turn.id", ondelete="SET NULL"), nullable=True)
    answer_text = Column(Text, nullable=False)
    key_point_marks = Column(JSON, nullable=True)
    model_outcome = Column(String(50), nullable=True)
    rule_outcome = Column(String(50), nullable=True)
    score = Column(Float, nullable=True)
    feedback = Column(JSON, nullable=True)
    needs_review = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    session = relationship("SessionModel", back_populates="turns")
    question = relationship("Question", back_populates="turns")
    parent_turn = relationship("Turn", remote_side=[id], backref="child_turns")


class ReviewQueueItem(Base):
    __tablename__ = "review_queue"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id = Column(String(36), ForeignKey("session.id", ondelete="CASCADE"), nullable=False, index=True)
    turn_id = Column(String(36), ForeignKey("turn.id", ondelete="CASCADE"), nullable=False, unique=True)
    reason = Column(String(1000), nullable=False, default="Student flagged this feedback")
    status = Column(String(20), nullable=False, default="open", index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    session = relationship("SessionModel", back_populates="review_items")


class LLMCall(Base):
    __tablename__ = "llm_call"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    trace_id = Column(String(36), nullable=True, index=True)
    session_id = Column(String(36), nullable=True, index=True)
    purpose = Column(String(100), nullable=False)
    provider = Column(String(50), nullable=False)
    model = Column(String(100), nullable=False)
    prompt_version = Column(String(50), nullable=False)
    input_tokens = Column(Integer, nullable=False, default=0)
    output_tokens = Column(Integer, nullable=False, default=0)
    latency_ms = Column(Float, nullable=False, default=0.0)
    cost_usd = Column(Float, nullable=False, default=0.0)
    error = Column(Text, nullable=True)
    fallback = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
