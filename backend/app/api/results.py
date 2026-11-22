import json
import logging
import os
from pathlib import Path
from typing import Any, Dict

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/results", tags=["evaluation"])
logger = logging.getLogger("vivaprep.api.results")


@router.get("/summary")
def get_results_summary() -> Dict[str, Any]:
    """Return latest evaluation summary files (read-only) for frontend results page."""
    results_dir = Path(os.getenv("EVAL_RESULTS_DIR", str(Path.cwd() / "eval" / "results")))
    summary = {
        "retrieval": None,
        "question_quality": None,
        "scoring": None,
        "followup": None,
        "injection": None,
        "perf": None,
        "model_comparison": None,
        "agreement": None,
        "failures": None,
    }
    filenames = {
        "retrieval": "retrieval_summary.json",
        "question_quality": "question_quality_summary.json",
        "scoring": "scoring_summary.json",
        "followup": "followup_summary.json",
        "injection": "injection_summary.json",
        "perf": "perf_summary.json",
        "model_comparison": "model_comparison_summary.json",
        "agreement": "agreement_summary.json",
        "failures": "failures_summary.json",
    }
    for key, filename in filenames.items():
        file_path = results_dir / filename
        if file_path.exists():
            try:
                summary[key] = json.loads(file_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                logger.exception("Could not read evaluation summary %s", file_path)
                raise HTTPException(status_code=500, detail=f"Could not read evaluation file {filename}") from exc
    return summary
