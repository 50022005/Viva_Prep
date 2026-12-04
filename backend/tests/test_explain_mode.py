from fastapi import HTTPException

from app.api.projects import create_explain_session, list_project_units
from app.models import CodeUnit, Edge, Project, Question, SessionModel
from app.schemas import ExplainSessionRequest


def test_explain_session_uses_unit_and_call_graph_context(db_session, test_user):
    project = Project(
        name="explain-repo",
        repo_url="https://github.com/example/explain-repo",
        commit_sha="e" * 40,
        owner_id=test_user.id,
        status="ready",
    )
    db_session.add(project)
    db_session.commit()
    caller = CodeUnit(
        project_id=project.id,
        file_path="app.py",
        name="main",
        qualified_name="app.main",
        kind="function",
        start_line=1,
        end_line=3,
        source="def main(): return calculate(3)",
    )
    target = CodeUnit(
        project_id=project.id,
        file_path="maths.py",
        name="calculate",
        qualified_name="maths.calculate",
        kind="function",
        start_line=5,
        end_line=8,
        source="def calculate(value):\n    if value < 0: return 0\n    return value * 2",
    )
    db_session.add_all([caller, target])
    db_session.commit()
    db_session.add(
        Edge(project_id=project.id, src_unit_id=caller.id, dst_unit_id=target.id, dst_name="calculate", kind="calls")
    )
    db_session.commit()

    units = list_project_units(project.id, db_session, test_user)["units"]
    result = create_explain_session(project.id, ExplainSessionRequest(unit_id=target.id), db_session, test_user)

    assert [item["id"] for item in units] == [caller.id, target.id]
    assert result.current_question.category == "code_understanding"
    assert "maths.calculate" in result.current_question.text
    assert len(result.current_question.evidence_units) == 2
    assert len(result.current_question.key_points) == 3
    session = db_session.get(SessionModel, result.id)
    question = db_session.query(Question).filter_by(session_id=result.id).one()
    assert session.project_id == project.id
    assert question.prompt_version == "explain.v1"
    assert question.topic_id == target.id


def test_explain_mode_does_not_expose_units_from_another_project(db_session, test_user):
    project = Project(
        name="explain-repo",
        repo_url="https://github.com/example/explain-repo",
        commit_sha="f" * 40,
        owner_id=test_user.id,
        status="ready",
    )
    other_project = Project(
        name="other",
        repo_url="https://github.com/example/other",
        commit_sha="a" * 40,
        owner_id=test_user.id,
        status="ready",
    )
    db_session.add_all([project, other_project])
    db_session.commit()
    unit = CodeUnit(
        project_id=other_project.id,
        file_path="other.py",
        name="secret",
        qualified_name="other.secret",
        kind="function",
        start_line=1,
        end_line=1,
        source="def secret(): pass",
    )
    db_session.add(unit)
    db_session.commit()
    try:
        create_explain_session(project.id, ExplainSessionRequest(unit_id=unit.id), db_session, test_user)
    except HTTPException as exc:
        assert exc.status_code == 404
    else:
        raise AssertionError("Explain mode must only use units from the selected project")
