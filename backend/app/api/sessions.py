from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import SessionModel
from app.schemas import (
    AnswerSubmit,
    SessionCreate,
    SessionReportResponse,
    SessionResponse,
    TurnResponse,
)

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=SessionResponse)
def create_session(payload: SessionCreate, db: Session = Depends(get_db)):
    """Initialize a viva session and generate initial question."""
    session = SessionModel(
        project_id=payload.project_id,
        difficulty=payload.difficulty.value,
        focus_categories=[c.value for c in payload.focus_categories],
        max_questions=payload.max_questions,
        status="in_progress",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return SessionResponse(
        id=session.id,
        project_id=session.project_id,
        difficulty=session.difficulty,
        focus_categories=session.focus_categories,
        max_questions=session.max_questions,
        status=session.status,
        created_at=session.created_at,
        current_question=None,
    )


@router.post("/{session_id}/answer", response_model=TurnResponse)
def submit_answer(session_id: str, payload: AnswerSubmit, db: Session = Depends(get_db)):
    """Evaluate student viva answer, update marks, and provide next action."""
    session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    # Stub for Phase 1/Phase 2
    return TurnResponse(
        turn_id="stub-turn-1",
        session_id=session.id,
        question_id="stub-question-1",
        score=1.0,
        model_outcome="correct_complete",
        rule_outcome="correct_complete",
        key_point_marks=[],
        feedback={"text": "Answer received."},
        next_question=None,
        session_completed=False,
    )


@router.get("/{session_id}/report", response_model=SessionReportResponse)
def get_session_report(session_id: str, db: Session = Depends(get_db)):
    """Generate final deterministic session report."""
    session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return SessionReportResponse(
        session_id=session.id,
        project_id=session.project_id,
        overall_score=0.0,
        category_scores={},
        difficulty_scores={},
        missed_key_points=[],
        revision_topics=[],
        summary="Session report initialized.",
    )
