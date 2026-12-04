import pytest
from fastapi import HTTPException

from app.config import settings
from app.models import CodeUnit, Project, SessionModel
from app.security import create_access_token, decode_access_token, hash_password, verify_password


def test_password_hashing_and_jwt_expiration():
    password_hash = hash_password("long-enough-test-password")
    assert password_hash != "long-enough-test-password"
    assert verify_password("long-enough-test-password", password_hash)
    assert not verify_password("wrong-password", password_hash)
    token = create_access_token("user-1", now=100)
    assert decode_access_token(token, now=101)["sub"] == "user-1"
    try:
        decode_access_token(token, now=100 + settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60)
    except HTTPException as exc:
        assert exc.status_code == 401
    else:
        pytest.fail("Expired access tokens must be rejected")


def test_register_login_and_unauthorized_access(client, db_session):
    response = client.post(
        "/auth/register",
        json={"email": "  Viva.User@Example.com ", "password": "correct-horse-battery"},
    )
    assert response.status_code == 201
    registered = response.json()
    assert registered["user"]["email"] == "viva.user@example.com"
    assert "password_hash" not in registered["user"]
    assert (
        client.post(
            "/auth/register", json={"email": "viva.user@example.com", "password": "correct-horse-battery"}
        ).status_code
        == 409
    )

    login = client.post(
        "/auth/login",
        json={"email": "VIVA.USER@example.com", "password": "correct-horse-battery"},
    )
    assert login.status_code == 200
    assert login.json()["access_token"]
    assert client.post("/auth/login", json={"email": "viva.user@example.com", "password": "wrong"}).status_code == 401

    client.headers.pop("Authorization")
    assert client.get("/projects/missing-project").status_code == 401
    client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
    assert client.get("/auth/me").json()["email"] == "viva.user@example.com"


def test_project_session_isolation_and_cascade_delete(client, db_session, test_user):
    owner_project = Project(
        name="owned-project",
        repo_url="https://github.com/example/owned-project",
        commit_sha="a" * 40,
        status="ready",
        owner_id=test_user.id,
    )
    db_session.add(owner_project)
    db_session.commit()
    unit = CodeUnit(
        project_id=owner_project.id,
        file_path="app.py",
        name="work",
        qualified_name="app.work",
        kind="function",
        start_line=1,
        end_line=1,
        source="def work(): pass",
    )
    session = SessionModel(project_id=owner_project.id, status="in_progress")
    db_session.add_all([unit, session])
    db_session.commit()
    project_id, unit_id, session_id = owner_project.id, unit.id, session.id

    second = client.post(
        "/auth/register", json={"email": "second@example.com", "password": "second-user-password"}
    ).json()
    client.headers["Authorization"] = f"Bearer {second['access_token']}"
    assert client.get(f"/projects/{project_id}").status_code == 404
    assert client.delete(f"/projects/{project_id}").status_code == 404
    assert client.get(f"/sessions/{session_id}").status_code == 404
    assert client.get(f"/sessions/{session_id}/report").status_code == 404
    assert client.post(f"/sessions/{session_id}/answer", json={"answer_text": "answer"}).status_code == 404

    client.headers["Authorization"] = f"Bearer {create_access_token(test_user.id)}"
    assert client.get(f"/projects/{project_id}").status_code == 200
    assert client.delete(f"/projects/{project_id}").status_code == 204
    assert db_session.query(Project).filter(Project.id == project_id).first() is None
    assert db_session.query(CodeUnit).filter(CodeUnit.id == unit_id).first() is None
    assert db_session.query(SessionModel).filter(SessionModel.id == session_id).first() is None
