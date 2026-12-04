from app.ingest.claim_extraction import ClaimBatch, ExtractedClaim, extract_project_claims
from app.ingest.conflicts import verify_claims
from app.models import Project, ReportChunk, ReportClaim
from app.viva.question_gen import execute_tool_call


def test_conflict_checker_reports_supported_and_contradicted_claims(tmp_path):
    (tmp_path / "app.py").write_text(
        "from fastapi import FastAPI\napp = FastAPI()\n@app.get('/health')\ndef health():\n    return {'ok': True}\n",
        encoding="utf-8",
    )
    (tmp_path / "requirements.txt").write_text("fastapi==0.1\n", encoding="utf-8")

    results = verify_claims(
        tmp_path,
        [
            {"claim": "The project uses FastAPI", "kind": "dependency", "value": "fastapi"},
            {"claim": "The project uses Flask", "kind": "dependency", "value": "flask"},
            {"claim": "The project has /health", "kind": "endpoint", "value": "/health"},
            {"claim": "The project has /missing", "kind": "endpoint", "value": "/missing"},
        ],
    )

    assert [item["status"] for item in results] == ["supported", "contradicted", "supported", "contradicted"]
    assert all(item["evidence"] for item in (results[0], results[2]))


def test_unknown_claim_kind_is_unverifiable(tmp_path):
    assert (
        verify_claims(tmp_path, [{"claim": "Uses a custom algorithm", "kind": "algorithm", "value": "custom"}])[0][
            "status"
        ]
        == "unverifiable"
    )


def test_report_claim_extraction_is_typed_and_restricted_to_project_chunks(db_session, test_user):
    project = Project(
        name="claims-test",
        repo_url="https://github.com/example/claims-test",
        commit_sha="abc123",
        owner_id=test_user.id,
        status="ready",
    )
    db_session.add(project)
    db_session.flush()
    chunk = ReportChunk(project_id=project.id, section="Architecture", page=2, text="Uses FastAPI.")
    db_session.add(chunk)
    db_session.commit()

    class FakeClient:
        def call_structured(self, messages, schema, **kwargs):
            return ClaimBatch(
                claims=[
                    ExtractedClaim(
                        report_chunk_id=chunk.id,
                        claim="The service uses FastAPI",
                        kind="dependency",
                        value="fastapi",
                    ),
                    ExtractedClaim(
                        report_chunk_id="foreign-chunk",
                        claim="Forged source reference",
                        kind="file",
                        value="app.py",
                    ),
                ]
            )

    result = extract_project_claims(project.id, db_session, client=FakeClient())
    assert len(result.claims) == 1
    assert result.claims[0].report_chunk_id == chunk.id


def test_question_report_tool_hides_contradicted_chunks(db_session, test_user):
    project = Project(
        name="question-filter-test",
        repo_url="https://github.com/example/question-filter-test",
        commit_sha="def456",
        owner_id=test_user.id,
        status="ready",
    )
    db_session.add(project)
    db_session.flush()
    supported = ReportChunk(project_id=project.id, section="Design", page=1, text="Supported design.")
    contradicted = ReportChunk(project_id=project.id, section="Design", page=2, text="Wrong old framework.")
    db_session.add_all([supported, contradicted])
    db_session.flush()
    db_session.add(
        ReportClaim(
            project_id=project.id,
            report_chunk_id=contradicted.id,
            commit_sha=project.commit_sha,
            claim="The project uses OldFramework",
            kind="dependency",
            value="oldframework",
            status="contradicted",
            evidence=[],
        )
    )
    db_session.commit()

    result = execute_tool_call("read_report_section", {"section": "design"}, project.id, db_session)
    assert [item["text"] for item in result["sections"]] == ["Supported design."]
