import logging
import re
from dataclasses import dataclass
from typing import List, Optional, Set

from sqlalchemy.orm import Session

from app.models import CodeUnit, Question, ReportChunk
from app.retrieval.base import cosine_similarity
from app.retrieval.embed import get_embedding_service
from app.schemas import CategoryEnum, DifficultyEnum

logger = logging.getLogger("vivaprep.viva.validators")

VALID_CATEGORIES: Set[str] = {c.value for c in CategoryEnum}
VALID_DIFFICULTIES: Set[str] = {d.value for d in DifficultyEnum}


@dataclass
class QuestionCandidate:
    category: str
    difficulty: str
    question: str
    evidence_unit_ids: List[str]
    report_chunk_ids: List[str]
    key_points: List[dict]
    rationale: str = ""


@dataclass
class ValidationResult:
    valid: bool
    error: Optional[str] = None


def has_long_verbatim_span(text_a: str, text_b: str, span_words: int = 8) -> bool:
    """Check if text_a contains an exact sequence of span_words consecutive words from text_b."""
    words_a = re.findall(r"\b\w+\b", text_a.lower())
    words_b = re.findall(r"\b\w+\b", text_b.lower())

    if len(words_a) < span_words or len(words_b) < span_words:
        return False

    b_spans = set()
    for i in range(len(words_b) - span_words + 1):
        span = " ".join(words_b[i:i + span_words])
        b_spans.add(span)

    for i in range(len(words_a) - span_words + 1):
        span = " ".join(words_a[i:i + span_words])
        if span in b_spans:
            return True
    return False


def validate_question(
    candidate: QuestionCandidate,
    project_id: str,
    session_id: Optional[str],
    db: Session,
    report_sim_threshold: float = 0.82,
    duplicate_sim_threshold: float = 0.85
) -> ValidationResult:
    """
    Deterministic validator enforcing Section 5.3 rules:
    1. Valid category and difficulty enums.
    2. Key points count is 3 to 6.
    3. Every evidence_unit_id exists in project with valid line spans.
    4. Question is not answerable by quoting report (no verbatim 8-word spans, similarity < threshold).
    5. Question is not a near-duplicate of prior questions in the session.
    """
    # 1. Enums validation
    if candidate.category not in VALID_CATEGORIES:
        return ValidationResult(valid=False, error=f"Invalid category '{candidate.category}'")
    if candidate.difficulty not in VALID_DIFFICULTIES:
        return ValidationResult(valid=False, error=f"Invalid difficulty '{candidate.difficulty}'")

    # 2. Key points count (3 to 6)
    kp_count = len(candidate.key_points)
    if kp_count < 3 or kp_count > 6:
        return ValidationResult(valid=False, error=f"Key points count must be between 3 and 6 (got {kp_count})")

    # 3. Evidence units validation
    if not candidate.evidence_unit_ids:
        return ValidationResult(valid=False, error="At least one evidence_unit_id is required")

    for uid in candidate.evidence_unit_ids:
        unit = db.query(CodeUnit).filter(
            CodeUnit.id == uid,
            CodeUnit.project_id == project_id
        ).first()
        if not unit:
            return ValidationResult(valid=False, error=f"Evidence unit '{uid}' does not exist in project {project_id}")
        if unit.start_line <= 0 or unit.end_line < unit.start_line:
            return ValidationResult(valid=False, error=f"Evidence unit '{uid}' has invalid line span {unit.start_line}-{unit.end_line}")

    # 4. Report plagiarism / recall check
    embedder = get_embedding_service()
    question_vec = embedder.embed_query(candidate.question)

    report_chunks = db.query(ReportChunk).filter(ReportChunk.project_id == project_id).all()
    for rc in report_chunks:
        # Check verbatim overlap (8+ words)
        if has_long_verbatim_span(candidate.question, rc.text, span_words=8):
            return ValidationResult(
                valid=False,
                error=f"Question contains verbatim span from report chunk {rc.id} (section: {rc.section})"
            )
        # Check embedding similarity
        if rc.embedding:
            sim = cosine_similarity(question_vec, rc.embedding)
            if sim >= report_sim_threshold:
                return ValidationResult(
                    valid=False,
                    error=f"Question too similar to report chunk {rc.id} (sim: {sim:.3f} >= {report_sim_threshold})"
                )

    # 5. Session near-duplicate check
    if session_id:
        existing_questions = db.query(Question).filter(Question.session_id == session_id).all()
        for eq in existing_questions:
            eq_vec = embedder.embed_query(eq.text)
            sim = cosine_similarity(question_vec, eq_vec)
            if sim >= duplicate_sim_threshold:
                return ValidationResult(
                    valid=False,
                    error=f"Question is duplicate of prior question {eq.id} (similarity: {sim:.3f})"
                )

    return ValidationResult(valid=True)
