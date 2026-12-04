#!/usr/bin/env python3
"""Exercise registration, ingestion, and one viva turn against a deployed API."""

import argparse
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.request
import uuid


def request_json(base: str, path: str, method: str = "GET", payload=None, token: str | None = None):
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read(1_000_000).decode("utf-8", errors="replace")
            return response.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        return exc.code, {}


def create_project(base: str, token: str, repo_url: str):
    boundary = "----VivaPrepSmoke" + secrets.token_hex(12)
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"repo_url\"\r\n\r\n{repo_url}\r\n"
        f"--{boundary}--\r\n"
    ).encode()
    request = urllib.request.Request(
        base + "/projects",
        data=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, {}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("base_url", help="Backend base URL, for example https://api.example.com")
    parser.add_argument("--repo-url", default=os.getenv("VIVAPREP_SMOKE_REPO_URL"))
    parser.add_argument("--wait-seconds", type=int, default=600)
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    passed = True
    project_id = None
    token = None

    status, health = request_json(base, "/health")
    ok = status == 200 and health.get("status") == "ok" and health.get("database") == "connected"
    print(f"{'PASS' if ok else 'FAIL'} health and database: HTTP {status}")
    passed &= ok
    if not ok:
        return 1
    if not args.repo_url:
        print("BLOCKED ingestion/session: pass --repo-url or set VIVAPREP_SMOKE_REPO_URL to a small public Python repository")
        return 1

    email = f"vivaprep-smoke-{uuid.uuid4().hex}@example.invalid"
    password = secrets.token_urlsafe(24)
    status, account = request_json(base, "/auth/register", "POST", {"email": email, "password": password})
    token = account.get("access_token")
    ok = status == 201 and bool(token)
    print(f"{'PASS' if ok else 'FAIL'} create disposable account: HTTP {status}")
    passed &= ok
    if not ok:
        return 1

    try:
        status, project = create_project(base, token, args.repo_url)
        project_id = project.get("id")
        ok = status == 200 and bool(project_id)
        print(f"{'PASS' if ok else 'FAIL'} start repository ingestion: HTTP {status}")
        passed &= ok
        if not ok:
            return 1

        deadline = time.monotonic() + max(1, args.wait_seconds)
        project_state = "pending"
        while time.monotonic() < deadline:
            status, project = request_json(base, f"/projects/{project_id}", token=token)
            if status != 200:
                break
            project_state = project.get("status", "unknown")
            if project_state in {"ready", "failed"}:
                break
            time.sleep(3)
        ok = project_state == "ready" and project.get("code_units_count", 0) > 0
        print(f"{'PASS' if ok else 'FAIL'} repository indexed: status {project_state}")
        passed &= ok
        if not ok:
            return 1

        status, session = request_json(
            base,
            "/sessions",
            "POST",
            {"project_id": project_id, "difficulty": "introductory", "focus_categories": [], "max_questions": 1},
            token,
        )
        session_id = session.get("id")
        ok = status == 200 and bool(session_id) and bool(session.get("current_question"))
        print(f"{'PASS' if ok else 'FAIL'} create viva session: HTTP {status}")
        passed &= ok
        if not ok:
            return 1

        status, _ = request_json(
            base,
            f"/sessions/{session_id}/answer",
            "POST",
            {"answer_text": "The function validates its inputs, executes the documented logic, and returns the result."},
            token,
        )
        ok = status == 200
        print(f"{'PASS' if ok else 'FAIL'} submit viva answer: HTTP {status}")
        passed &= ok
        return 0 if passed else 1
    finally:
        if project_id and token:
            status, _ = request_json(base, f"/projects/{project_id}", "DELETE", token=token)
            print(f"{'PASS' if status == 204 else 'WARN'} cleanup smoke project: HTTP {status}")


if __name__ == "__main__":
    sys.exit(main())
