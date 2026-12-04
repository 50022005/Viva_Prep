from datetime import datetime, timedelta

import pytest
from fastapi import HTTPException

from app.api.sessions import get_session, submit_answer
from app.models import Project, SessionModel
from app.schemas import AnswerSubmit


def test_get_session_expires_timer_on_server(db_session, test_user):
    project = Project(
        name="timed-repo",
        repo_url="https://github.com/example/timed-repo",
        commit_sha="1" * 40,
        owner_id=test_user.id,
        status="ready",
    )
    db_session.add(project)
    db_session.commit()
    session = SessionModel(
        project_id=project.id,
        status="in_progress",
        time_limit_seconds=60,
        created_at=datetime.utcnow() - timedelta(seconds=90),
    )
    db_session.add(session)
    db_session.commit()

    response = get_session(session.id, db_session, test_user)

    assert response.status == "timed_out"
    assert response.remaining_time_seconds == 0
    assert db_session.get(SessionModel, session.id).status == "timed_out"


def test_timed_out_session_rejects_answers(db_session, test_user):
    project = Project(
        name="timed-repo",
        repo_url="https://github.com/example/timed-repo",
        commit_sha="2" * 40,
        owner_id=test_user.id,
        status="ready",
    )
    db_session.add(project)
    db_session.commit()
    session = SessionModel(
        project_id=project.id,
        status="in_progress",
        time_limit_seconds=60,
        created_at=datetime.utcnow() - timedelta(seconds=90),
    )
    db_session.add(session)
    db_session.commit()

    with pytest.raises(HTTPException) as exc:
        submit_answer(session.id, AnswerSubmit(answer_text="too late"), db_session, test_user)
    assert exc.value.status_code == 409
    assert db_session.get(SessionModel, session.id).status == "timed_out"
