from types import SimpleNamespace

from fastapi import BackgroundTasks, HTTPException

from app.api.projects import list_project_versions, reindex_project
from app.models import Project, SessionModel
from app.schemas import ReindexRequest


def test_reindex_keeps_existing_session_on_original_commit(db_session, test_user):
    project = Project(
        name="versioned-repo",
        repo_url="https://github.com/example/versioned-repo",
        commit_sha="a" * 40,
        owner_id=test_user.id,
        status="ready",
    )
    db_session.add(project)
    db_session.commit()
    session = SessionModel(project_id=project.id, status="completed")
    db_session.add(session)
    db_session.commit()

    tasks = BackgroundTasks()
    new_project = reindex_project(
        project.id,
        ReindexRequest(commit_sha="b" * 40),
        tasks,
        db_session,
        test_user,
    )

    assert new_project.commit_sha == "b" * 40
    assert len(tasks.tasks) == 1
    assert db_session.get(Project, project.id).commit_sha == "a" * 40
    assert db_session.get(SessionModel, session.id).project_id == project.id
    versions = list_project_versions(new_project.id, db_session, test_user)["versions"]
    assert [item["commit_sha"] for item in versions] == ["a" * 40, "b" * 40]


def test_reindex_rejects_current_commit_and_foreign_project(db_session, test_user):
    project = Project(
        name="versioned-repo",
        repo_url="https://github.com/example/versioned-repo",
        commit_sha="a" * 40,
        owner_id=test_user.id,
        status="ready",
    )
    db_session.add(project)
    db_session.commit()

    try:
        reindex_project(
            project.id,
            ReindexRequest(commit_sha="a" * 40),
            BackgroundTasks(),
            db_session,
            test_user,
        )
    except HTTPException as exc:
        assert exc.status_code == 409
    else:
        raise AssertionError("Reindexing the already indexed commit must fail")

    try:
        list_project_versions(project.id, db_session, SimpleNamespace(id="another-user"))
    except HTTPException as exc:
        assert exc.status_code == 404
    else:
        raise AssertionError("A different owner must not list project versions")
