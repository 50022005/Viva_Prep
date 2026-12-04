from app.ingest.conflicts import verify_claims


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
