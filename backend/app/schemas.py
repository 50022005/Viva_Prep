from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DifficultyEnum(str, Enum):
    introductory = "introductory"
    intermediate = "intermediate"
    advanced = "advanced"


class CategoryEnum(str, Enum):
    code_understanding = "code_understanding"
    debugging = "debugging"
    design_justification = "design_justification"
    technical_alternatives = "technical_alternatives"
    implementation_decisions = "implementation_decisions"
    evaluation_methodology = "evaluation_methodology"


class RuleOutcomeEnum(str, Enum):
    correct_complete = "correct_complete"
    incomplete = "incomplete"
    partially_correct = "partially_correct"
    conceptual_misunderstanding = "conceptual_misunderstanding"


# --- Health ---
class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "0.1.0"
    database: str = "connected"


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=320)
    password: str = Field(..., min_length=10, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=320)
    password: str = Field(..., min_length=1, max_length=128)


class GitHubTokenRequest(BaseModel):
    token: str = Field(..., min_length=20, max_length=500)


class UserResponse(BaseModel):
    id: str
    email: str
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# --- Projects ---
class ProjectCreate(BaseModel):
    name: Optional[str] = None
    repo_url: str = Field(..., description="GitHub repository URL")
    commit_sha: Optional[str] = Field(None, description="Optional pinned commit SHA; resolves HEAD if omitted")


class ReindexRequest(BaseModel):
    commit_sha: str = Field(..., min_length=40, max_length=40, pattern="^[0-9a-fA-F]{40}$")


class ExplainSessionRequest(BaseModel):
    unit_id: str
    difficulty: DifficultyEnum = DifficultyEnum.intermediate


class MutationAnswerRequest(BaseModel):
    answer: str = Field(..., min_length=1, max_length=32)


class CodeUnitSummary(BaseModel):
    id: str
    file_path: str
    name: str
    qualified_name: str
    kind: str
    start_line: int
    end_line: int


class ProjectResponse(BaseModel):
    id: str
    name: str
    repo_url: str
    commit_sha: str
    report_filename: Optional[str] = None
    status: str
    created_at: datetime
    code_units_count: int = 0
    edges_count: int = 0
    report_chunks_count: int = 0


# --- Question & Viva ---
class KeyPoint(BaseModel):
    id: Optional[str] = None
    statement: str


class EvidenceItem(BaseModel):
    unit_id: str
    file_path: str
    qualified_name: str
    start_line: int
    end_line: int
    source_snippet: str
    commit_sha: str
    reference_string: str  # e.g., "app/main.py:10-25 @ a1b2c3d"


class QuestionResponse(BaseModel):
    id: str
    session_id: str
    category: str
    difficulty: str
    text: str
    evidence_units: List[EvidenceItem] = []
    key_points: List[Dict[str, Any]] = []


# --- Session ---
class SessionCreate(BaseModel):
    project_id: str
    difficulty: DifficultyEnum = DifficultyEnum.intermediate
    focus_categories: List[CategoryEnum] = []
    max_questions: int = Field(default=6, ge=1, le=20)
    time_limit_seconds: Optional[int] = Field(default=None, ge=60, le=7200)


class SessionResponse(BaseModel):
    id: str
    project_id: str
    difficulty: str
    focus_categories: List[str]
    max_questions: int
    status: str
    created_at: datetime
    remaining_time_seconds: Optional[int] = None
    current_question: Optional[QuestionResponse] = None


class AnswerSubmit(BaseModel):
    answer_text: str = Field(..., max_length=4000, min_length=1)


class FlagFeedbackRequest(BaseModel):
    reason: str = Field(default="Student flagged this feedback", max_length=1000)


class KeyPointMark(BaseModel):
    id: Optional[str] = None
    status: str  # covered | partial | missing | contradicted
    quote_from_answer: Optional[str] = None
    evidence_ref: Optional[str] = None


class TurnResponse(BaseModel):
    turn_id: str
    session_id: str
    question_id: str
    score: float
    model_outcome: str
    rule_outcome: str
    key_point_marks: List[Dict[str, Any]]
    feedback: Dict[str, Any]
    next_question: Optional[QuestionResponse] = None
    session_completed: bool = False
    needs_review: bool = False
    remaining_time_seconds: Optional[int] = None


# --- Report ---
class SessionReportResponse(BaseModel):
    session_id: str
    project_id: str
    overall_score: float
    category_scores: Dict[str, float]
    difficulty_scores: Dict[str, float]
    missed_key_points: List[Dict[str, Any]]
    revision_topics: List[Dict[str, Any]]
    summary: str
    time_per_question: List[Dict[str, Any]] = []
    elapsed_seconds: int = 0
    time_limit_seconds: Optional[int] = None
