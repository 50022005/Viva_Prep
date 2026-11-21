import json
from pathlib import Path
from typing import Any, Dict

from fastapi import APIRouter

router = APIRouter(prefix="/results", tags=["evaluation"])


@router.get("/summary")
def get_results_summary() -> Dict[str, Any]:
    """Return latest evaluation summary files (read-only) for frontend results page."""
    results_dir = Path("eval/results")
    summary = {
        "retrieval": None,
        "question_quality": None,
        "scoring": None,
        "followup": None,
        "injection": None,
        "perf": None,
    }
    for key in summary.keys():
        file_path = results_dir / f"{key}_summary.json"
        if file_path.exists():
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    summary[key] = json.load(f)
            except Exception:
                pass
    return summary
