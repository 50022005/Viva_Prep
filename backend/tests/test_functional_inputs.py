from app.config import settings


def test_project_rejects_non_github_repository_url(client):
    response = client.post("/projects", data={"repo_url": "https://example.org/not-a-github-repo"})

    assert response.status_code == 422
    assert response.json()["detail"] == "Repository must be a public HTTPS GitHub URL"


def test_project_rejects_oversized_report_upload(client, monkeypatch):
    monkeypatch.setattr(settings, "MAX_REPORT_SIZE_BYTES", 10)
    response = client.post(
        "/projects",
        data={"repo_url": "https://github.com/example/sample"},
        files={"report": ("report.pdf", b"%PDF-123456", "application/pdf")},
    )

    assert response.status_code == 413
    assert response.json()["detail"] == "Report exceeds the 10 MiB upload limit"
