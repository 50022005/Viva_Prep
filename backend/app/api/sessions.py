import logging
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import CodeUnit, Project, Question, ReviewQueueItem, SessionModel, Turn, User
from app.schemas import (
    AnswerSubmit,
    EvidenceItem,
    FlagFeedbackRequest,
    QuestionResponse,
    SessionCreate,
    SessionReportResponse,
    SessionResponse,
    TurnResponse,
)
from app.security import get_current_user
from app.viva.assess import AssessmentResult, assess_student_answer
from app.viva.policy import decide_next_step, generate_followup_question
from app.viva.question_gen import generate_viva_question
from app.viva.report_gen import generate_session_report
from app.viva.topic_selector import select_next_topic

router = APIRouter(prefix="/sessions", tags=["sessions"])
logger = logging.getLogger("vivaprep.api.sessions")


def _remaining_time(session: SessionModel) -> int | None:
    if session.time_limit_seconds is None:
        return None
    elapsed = max(0, int((datetime.utcnow() - session.created_at).total_seconds()))
    return max(0, session.time_limit_seconds - elapsed)


def _expire_session_if_needed(session: SessionModel, db: Session) -> int | None:
    remaining = _remaining_time(session)
    if remaining == 0 and session.status == "in_progress":
        session.status = "timed_out"
        db.commit()
    return remaining


@router.post("/{session_id}/turns/{turn_id}/flag", status_code=201)
def flag_feedback(
    session_id: str,
    turn_id: str,
    payload: FlagFeedbackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = _owned_session(session_id, current_user.id, db)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    turn = db.query(Turn).filter(Turn.id == turn_id, Turn.session_id == session.id).first()
    if not turn:
        raise HTTPException(status_code=404, detail="Turn not found")
    if db.query(ReviewQueueItem.id).filter(ReviewQueueItem.turn_id == turn.id).first():
        raise HTTPException(status_code=409, detail="This feedback has already been flagged")
    item = ReviewQueueItem(
        user_id=current_user.id,
        session_id=session.id,
        turn_id=turn.id,
        reason=payload.reason.strip() or "Student flagged this feedback",
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "status": item.status, "created_at": item.created_at}


def _owned_session(session_id: str, user_id: str, db: Session) -> SessionModel | None:
    return (
        db.query(SessionModel)
        .join(Project, SessionModel.project_id == Project.id)
        .filter(SessionModel.id == session_id, Project.owner_id == user_id)
        .first()
    )


def _build_question_response(q: Question, db: Session) -> QuestionResponse:
    """Build API question response including evidence snippet details."""
    evidence_items = []
    if q.evidence_unit_ids:
        units = db.query(CodeUnit).filter(CodeUnit.id.in_(q.evidence_unit_ids)).all()
        project = db.query(Project).filter(Project.id == units[0].project_id).first() if units else None
        sha = project.commit_sha if project else "head"
        sha_short = sha[:7]

        for u in units:
            evidence_items.append(
                EvidenceItem(
                    unit_id=u.id,
                    file_path=u.file_path,
                    qualified_name=u.qualified_name,
                    start_line=u.start_line,
                    end_line=u.end_line,
                    source_snippet=u.source[:1500],
                    commit_sha=sha,
                    reference_string=f"{u.file_path}:{u.start_line}-{u.end_line} @ {sha_short}",
                )
            )

    return QuestionResponse(
        id=q.id,
        session_id=q.session_id,
        category=q.category,
        difficulty=q.difficulty,
        text=q.text,
        evidence_units=evidence_items,
        key_points=q.key_points or [],
    )


@router.post("", response_model=SessionResponse)
def create_session(
    payload: SessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Initialize a viva session and generate the initial evidence-grounded question."""
    project = db.query(Project).filter(Project.id == payload.project_id, Project.owner_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    session = SessionModel(
        id=str(uuid.uuid4()),
        project_id=payload.project_id,
        difficulty=payload.difficulty.value,
        focus_categories=[c.value for c in payload.focus_categories],
        max_questions=payload.max_questions,
        time_limit_seconds=payload.time_limit_seconds,
        status="in_progress",
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    # Deterministically select first topic and generate question
    try:
        target_unit, category = select_next_topic(
            project_id=project.id, session_id=session.id, db=db, focus_categories=session.focus_categories
        )

        initial_question = generate_viva_question(
            project_id=project.id,
            session_id=session.id,
            target_unit=target_unit,
            category=category,
            difficulty=session.difficulty,
            db=db,
        )
        current_q_resp = _build_question_response(initial_question, db)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate initial question: {e}") from e

    return SessionResponse(
        id=session.id,
        project_id=session.project_id,
        difficulty=session.difficulty,
        focus_categories=session.focus_categories,
        max_questions=session.max_questions,
        status=session.status,
        created_at=session.created_at,
        current_question=current_q_resp,
        remaining_time_seconds=_remaining_time(session),
    )


@router.get("/{session_id}", response_model=SessionResponse)
def get_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve session state and current active question."""
    session = _owned_session(session_id, current_user.id, db)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    remaining = _expire_session_if_needed(session, db)

    # Get latest question in session
    latest_q = db.query(Question).filter(Question.session_id == session_id).order_by(Question.created_at.desc()).first()
    q_resp = _build_question_response(latest_q, db) if latest_q else None

    return SessionResponse(
        id=session.id,
        project_id=session.project_id,
        difficulty=session.difficulty,
        focus_categories=session.focus_categories,
        max_questions=session.max_questions,
        status=session.status,
        created_at=session.created_at,
        current_question=q_resp,
        remaining_time_seconds=remaining,
    )


@router.post("/{session_id}/answer", response_model=TurnResponse)
def submit_answer(
    session_id: str,
    payload: AnswerSubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Evaluate student viva answer, record turn, execute adaptive policy,
    and return next question or complete session.
    """
    session = _owned_session(session_id, current_user.id, db)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    _expire_session_if_needed(session, db)
    if session.status == "timed_out":
        raise HTTPException(
            status_code=409, detail="Mock viva time has expired. Open the session report to review your results."
        )

    if session.status == "completed":
        raise HTTPException(status_code=400, detail="Viva session is already completed.")

    # Find the current active question (latest without an answer turn)
    active_q = (
        db.query(Question)
        .filter(Question.session_id == session_id, ~Question.turns.any())
        .order_by(Question.created_at.desc())
        .first()
    )
    if not active_q:
        raise HTTPException(status_code=400, detail="No active question found in session.")

    # 1. Assess Answer
    try:
        assessment = assess_student_answer(question=active_q, student_answer=payload.answer_text, db=db)
    except Exception:
        logger.exception("Assessment failed; persisting a needs-review result")
        assessment = AssessmentResult(
            score=0.0,
            model_outcome="needs_review",
            rule_outcome="incomplete",
            key_point_marks=[{"id": point.get("id"), "status": "missing"} for point in active_q.key_points or []],
            feedback={"summary": "Automatic assessment failed. This answer has been marked for human review."},
            needs_review=True,
        )

    # Find parent turn if this is a follow-up
    last_turn = db.query(Turn).filter(Turn.session_id == session_id).order_by(Turn.created_at.desc()).first()

    # 2. Persist Turn
    turn = Turn(
        id=str(uuid.uuid4()),
        session_id=session.id,
        question_id=active_q.id,
        parent_turn_id=last_turn.id if last_turn else None,
        answer_text=payload.answer_text,
        key_point_marks=assessment.key_point_marks,
        model_outcome=assessment.model_outcome,
        rule_outcome=assessment.rule_outcome,
        score=assessment.score,
        feedback=assessment.feedback,
        needs_review=assessment.needs_review,
    )
    db.add(turn)
    db.commit()
    db.refresh(turn)

    # 3. Apply Adaptive Policy
    next_action = decide_next_step(session=session, last_turn=turn, db=db)

    next_question_resp = None
    if next_action.end_session:
        session.status = "completed"
        db.commit()
    else:
        # Generate next question
        next_q = generate_followup_question(session=session, action=next_action, parent_turn=turn, db=db)
        next_question_resp = _build_question_response(next_q, db)

    return TurnResponse(
        turn_id=turn.id,
        session_id=session.id,
        question_id=active_q.id,
        score=turn.score,
        model_outcome=turn.model_outcome or "incomplete",
        rule_outcome=turn.rule_outcome or "incomplete",
        key_point_marks=turn.key_point_marks or [],
        feedback=turn.feedback or {},
        next_question=next_question_resp,
        session_completed=(session.status == "completed"),
        needs_review=turn.needs_review,
        remaining_time_seconds=_remaining_time(session),
    )


@router.get("/{session_id}/report", response_model=SessionReportResponse)
def get_session_report(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not _owned_session(session_id, current_user.id, db):
        raise HTTPException(status_code=404, detail="Session not found")
    """Generate final deterministic session report."""
    try:
        report_data = generate_session_report(session_id=session_id, db=db)
        return SessionReportResponse(**report_data)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
