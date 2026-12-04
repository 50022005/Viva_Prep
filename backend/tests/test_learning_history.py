from types import SimpleNamespace

from fastapi import HTTPException

from app.api.projects import get_project_progress, get_question_bank, get_revision_plan
from app.models import CodeUnit, Project, Question, SessionModel, Turn


def test_question_bank_progress_and_revision_plan_are_derived_from_turns(db_session, test_user):
    project = Project(
        name="history-repo",
        repo_url="https://github.com/example/history-repo",
        commit_sha="c" * 40,
        owner_id=test_user.id,
        status="ready",
    )
    db_session.add(project)
    db_session.commit()
    unit = CodeUnit(
        project_id=project.id,
        file_path="src/core.py",
        name="compute",
        qualified_name="src.core.compute",
        kind="function",
        start_line=1,
        end_line=4,
        source="def compute(x): return x",
    )
    session = SessionModel(project_id=project.id, status="completed")
    db_session.add_all([unit, session])
    db_session.commit()
    question = Question(
        session_id=session.id,
        topic_id=unit.id,
        category="debugging",
        difficulty="intermediate",
        text="What happens for zero?",
        evidence_unit_ids=[unit.id],
        key_points=[{"id": "k1", "statement": "Handles zero"}],
        prompt_version="test",
        model="test",
    )
    missed_question = Question(
        session_id=session.id,
        topic_id=unit.id,
        category="debugging",
        difficulty="advanced",
        text="What is the invariant?",
        evidence_unit_ids=[unit.id],
        key_points=[],
        prompt_version="test",
        model="test",
    )
    db_session.add_all([question, missed_question])
    db_session.commit()
    db_session.add_all(
        [
            Turn(session_id=session.id, question_id=question.id, answer_text="It returns zero", score=0.5),
            Turn(session_id=session.id, question_id=missed_question.id, answer_text="Not sure", score=0.0),
        ]
    )
    db_session.commit()

    bank = get_question_bank(
        project.id, missed=False, category="debugging", unit_id=unit.id, db=db_session, current_user=test_user
    )
    missed = get_question_bank(project.id, missed=True, unit_id=unit.id, db=db_session, current_user=test_user)
    progress = get_project_progress(project.id, db_session, test_user)
    plan = get_revision_plan(project.id, db_session, test_user)

    assert len(bank["questions"]) == 2
    assert len(missed["questions"]) == 2
    assert progress["answered_count"] == 2
    assert progress["category_scores"]["debugging"] == 0.25
    assert plan["items"][0]["unit_id"] == unit.id
    assert plan["items"][0]["average_score"] == 0.25
    assert plan["items"][0]["reference"].endswith("@ ccccccc")


def test_learning_history_endpoints_enforce_project_ownership(db_session, test_user):
    project = Project(
        name="private-repo",
        repo_url="https://github.com/example/private-repo",
        commit_sha="d" * 40,
        owner_id=test_user.id,
        status="ready",
    )
    db_session.add(project)
    db_session.commit()

    for endpoint in (get_question_bank, get_project_progress, get_revision_plan):
        try:
            if endpoint is get_question_bank:
                endpoint(project.id, db=db_session, current_user=SimpleNamespace(id="other"))
            else:
                endpoint(project.id, db_session, SimpleNamespace(id="other"))
        except HTTPException as exc:
            assert exc.status_code == 404
        else:
            raise AssertionError("Learning history must be scoped to the project owner")
