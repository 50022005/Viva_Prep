import json
import tempfile
from pathlib import Path


def test_results_summary_reads_all_evaluation_files(client, monkeypatch):
    with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
        results_dir = Path(directory)
        (results_dir / "model_comparison_summary.json").write_text(
            json.dumps({"status": "COMPUTED", "models": ["model-a", "model-b"]}),
            encoding="utf-8",
        )
        monkeypatch.setenv("EVAL_RESULTS_DIR", str(results_dir))

        response = client.get("/results/summary")

        assert response.status_code == 200
        data = response.json()
        assert data["model_comparison"]["status"] == "COMPUTED"
        assert data["agreement"] is None
        assert data["failures"] is None


def test_results_summary_reports_invalid_json(client, monkeypatch):
    with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
        results_dir = Path(directory)
        (results_dir / "retrieval_summary.json").write_text("{invalid", encoding="utf-8")
        monkeypatch.setenv("EVAL_RESULTS_DIR", str(results_dir))

        response = client.get("/results/summary")

        assert response.status_code == 500
        assert response.json()["detail"] == "Could not read evaluation file retrieval_summary.json"
