from pathlib import Path

from app.ingest.indexer import run_project_indexing
from app.models import CodeUnit, Edge, Project, ReportChunk

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_end_to_end_ingestion(db_session, client, test_user):
    # Create project
    proj = Project(
        name="sample-fixture-repo",
        repo_url=str(FIXTURES_DIR / "sample_repo"),
        commit_sha="fixture-sha-123456",
        status="pending",
        owner_id=test_user.id,
    )
    db_session.add(proj)
    db_session.commit()
    db_session.refresh(proj)

    report_pdf = str(FIXTURES_DIR / "sample_report.pdf")

    # Run indexing
    updated_proj = run_project_indexing(
        project_id=proj.id,
        repo_url=proj.repo_url,
        commit_sha=proj.commit_sha,
        report_file_path=report_pdf,
        db=db_session,
    )

    assert updated_proj.status == "ready"

    # Verify CodeUnits in DB
    units = db_session.query(CodeUnit).filter(CodeUnit.project_id == proj.id).all()
    assert len(units) >= 6
    kinds = {u.kind for u in units}
    assert "function" in kinds
    assert "class" in kinds
    assert "method" in kinds

    # Verify Edges in DB
    edges = db_session.query(Edge).filter(Edge.project_id == proj.id).all()
    assert len(edges) > 0
    resolved_edges = [e for e in edges if e.dst_unit_id is not None]
    assert len(resolved_edges) > 0

    # Verify Report Chunks in DB
    chunks = db_session.query(ReportChunk).filter(ReportChunk.project_id == proj.id).all()
    assert len(chunks) >= 2
    assert any("VivaPrep" in c.text for c in chunks)

    # Verify via API endpoint
    res = client.get(f"/projects/{proj.id}")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ready"
    assert data["code_units_count"] == len(units)
    assert data["edges_count"] == len(edges)
    assert data["report_chunks_count"] == len(chunks)
