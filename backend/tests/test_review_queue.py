import pytest
from fastapi import HTTPException

from app.api.sessions import flag_feedback
from app.models import Project, Question, ReviewQueueItem, SessionModel, Turn
from app.schemas import FlagFeedbackRequest


def test_student_can_flag_owned_feedback_once(db_session, test_user):
    project = Project(
        name="flag-test",
        repo_url="https://github.com/example/flag-test",
        commit_sha="1234567",
        owner_id=test_user.id,
        status="ready",
    )
    db_session.add(project)
    db_session.flush()
    session = SessionModel(project_id=project.id, difficulty="intermediate", focus_categories=[], max_questions=1)
    db_session.add(session)
    db_session.flush()
    question = Question(
        session_id=session.id,
        category="code_understanding",
        difficulty="intermediate",
        text="Explain this function.",
        evidence_unit_ids=[],
        report_chunk_ids=[],
        key_points=[],
        prompt_version="v2",
        model="test",
    )
    db_session.add(question)
    db_session.flush()
    turn = Turn(
        session_id=session.id,
        question_id=question.id,
        answer_text="Answer",
        feedback={"summary": "Feedback"},
        score=0.5,
    )
    db_session.add(turn)
    db_session.commit()

    created = flag_feedback(
        session.id, turn.id, FlagFeedbackRequest(reason="Evidence looks wrong"), db_session, test_user
    )
    assert created["status"] == "open"
    assert db_session.query(ReviewQueueItem).filter_by(turn_id=turn.id).one().reason == "Evidence looks wrong"
    with pytest.raises(HTTPException) as exc:
        flag_feedback(session.id, turn.id, FlagFeedbackRequest(), db_session, test_user)
    assert exc.value.status_code == 409
