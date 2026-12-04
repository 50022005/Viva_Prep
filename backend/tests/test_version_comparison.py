from fastapi import HTTPException

from app.api.projects import compare_project_versions, reask_changed_question
from app.models import CodeUnit, Project, Question, SessionModel, Turn


def test_compare_versions_reports_unit_change_affected_question_and_score_delta(db_session, test_user):
    base = Project(
        name="compare-repo",
        repo_url="https://github.com/example/compare-repo",
        commit_sha="a" * 40,
        owner_id=test_user.id,
        status="ready",
    )
    db_session.add(base)
    db_session.commit()
    newer = Project(
        name=base.name,
        repo_url=base.repo_url,
        commit_sha="b" * 40,
        owner_id=test_user.id,
        version_group_id=base.id,
        status="ready",
    )
    db_session.add(newer)
    db_session.commit()
    old_unit = CodeUnit(
        project_id=base.id,
        file_path="src/math.py",
        name="calculate",
        qualified_name="src.math.calculate",
        kind="function",
        start_line=1,
        end_line=2,
        source="def calculate(x): return x + 1",
    )
    new_unit = CodeUnit(
        project_id=newer.id,
        file_path="src/math.py",
        name="calculate",
        qualified_name="src.math.calculate",
        kind="function",
        start_line=1,
        end_line=2,
        source="def calculate(x): return x + 2",
    )
    old_session = SessionModel(project_id=base.id, status="completed")
    new_session = SessionModel(project_id=newer.id, status="completed")
    db_session.add_all([old_unit, new_unit, old_session, new_session])
    db_session.commit()
    old_question = Question(
        session_id=old_session.id,
        topic_id=old_unit.id,
        category="debugging",
        difficulty="intermediate",
        text="Why add one?",
        evidence_unit_ids=[old_unit.id],
        key_points=[],
        prompt_version="test",
        model="test",
    )
    new_question = Question(
        session_id=new_session.id,
        topic_id=new_unit.id,
        category="debugging",
        difficulty="intermediate",
        text="Why add two?",
        evidence_unit_ids=[new_unit.id],
        key_points=[],
        prompt_version="test",
        model="test",
    )
    db_session.add_all([old_question, new_question])
    db_session.commit()
    db_session.add_all(
        [
            Turn(session_id=old_session.id, question_id=old_question.id, answer_text="one", score=0.25),
            Turn(session_id=new_session.id, question_id=new_question.id, answer_text="two", score=0.75),
        ]
    )
    db_session.commit()

    result = compare_project_versions(newer.id, base.id, db_session, test_user)
    assert result["unit_changes"][0]["status"] == "changed"
    assert result["affected_questions"][0]["id"] == old_question.id
    assert result["category_score_changes"]["debugging"]["delta"] == 0.5

    reasked = reask_changed_question(newer.id, old_question.id, db_session, test_user)
    assert reasked.project_id == newer.id
    assert reasked.current_question.evidence_units[0].commit_sha == "b" * 40
    assert "calculate" in reasked.current_question.text


def test_reask_rejects_question_from_another_history(db_session, test_user):
    project_a = Project(
        name="a",
        repo_url="https://github.com/example/a",
        commit_sha="c" * 40,
        owner_id=test_user.id,
        status="ready",
    )
    project_b = Project(
        name="b",
        repo_url="https://github.com/example/b",
        commit_sha="d" * 40,
        owner_id=test_user.id,
        status="ready",
    )
    db_session.add_all([project_a, project_b])
    db_session.commit()
    unit = CodeUnit(
        project_id=project_a.id,
        file_path="a.py",
        name="work",
        qualified_name="work",
        kind="function",
        start_line=1,
        end_line=1,
        source="def work(): return 1",
    )
    session = SessionModel(project_id=project_a.id, status="completed")
    db_session.add_all([unit, session])
    db_session.commit()
    question = Question(
        session_id=session.id,
        topic_id=unit.id,
        category="debugging",
        difficulty="intermediate",
        text="Question",
        evidence_unit_ids=[unit.id],
        key_points=[],
        prompt_version="test",
        model="test",
    )
    db_session.add(question)
    db_session.commit()
    try:
        reask_changed_question(project_b.id, question.id, db_session, test_user)
    except HTTPException as exc:
        assert exc.status_code == 422
    else:
        raise AssertionError("A question from another project history must not be re-asked")
