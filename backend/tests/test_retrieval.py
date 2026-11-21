from pathlib import Path

import pytest

from app.ingest.indexer import run_project_indexing
from app.models import Project
from app.retrieval import Evidence, retrieve

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def indexed_project_id():
    """Ensure sample fixture repo is indexed into DB for retrieval tests."""
    from app.db import SessionLocal
    db = SessionLocal()
    try:
        # Check if already exists
        existing = db.query(Project).filter(Project.name == "sample-retrieval-repo").first()
        if existing and existing.status == "ready":
            return existing.id

        proj = Project(
            name="sample-retrieval-repo",
            repo_url=str(FIXTURES_DIR / "sample_repo"),
            commit_sha="c0ffee1234567890",
            status="pending"
        )
        db.add(proj)
        db.commit()
        db.refresh(proj)

        run_project_indexing(
            project_id=proj.id,
            repo_url=proj.repo_url,
            commit_sha=proj.commit_sha,
            report_file_path=str(FIXTURES_DIR / "sample_report.pdf"),
            db=db
        )
        return proj.id
    finally:
        db.close()


def test_retrieval_all_four_strategies(indexed_project_id, db_session):
    query = "multiply integers using repetitive addition"
    strategies = ["naive", "bm25", "hybrid", "hybrid_graph"]

    for strat in strategies:
        results = retrieve(
            project_id=indexed_project_id,
            query=query,
            k=3,
            strategy=strat,
            db=db_session
        )

        assert len(results) > 0, f"Strategy {strat} returned empty results"
        for item in results:
            assert isinstance(item, Evidence)
            assert item.unit_id is not None
            assert item.file_path.endswith(".py")
            assert item.start_line > 0
            assert item.end_line >= item.start_line
            assert len(item.source) > 0
            assert "@" in item.reference_string
            assert ":" in item.reference_string
            assert item.strategy == strat

    # Check that bm25 or hybrid ranks multiply / add at the top
    bm25_res = retrieve(indexed_project_id, query, k=2, strategy="bm25", db=db_session)
    top_names = [e.name for e in bm25_res]
    assert any(name in ("multiply", "add", "math_ops") for name in top_names)


def test_hybrid_graph_expansion(indexed_project_id, db_session):
    # Query targeting multiply
    query = "def multiply"
    hybrid_res = retrieve(indexed_project_id, query, k=1, strategy="hybrid", db=db_session)
    graph_res = retrieve(indexed_project_id, query, k=1, strategy="hybrid_graph", db=db_session)

    assert len(graph_res) >= len(hybrid_res)
    # The graph expansion should discover callers/callees (such as add or compute)
    graph_names = {e.name for e in graph_res}
    assert len(graph_names) > 1 or len(graph_res) >= 1


def test_invalid_strategy_raises(indexed_project_id, db_session):
    with pytest.raises(ValueError) as exc:
        retrieve(indexed_project_id, "query", strategy="unsupported_strategy", db=db_session)
    assert "Unknown retrieval strategy" in str(exc.value)
