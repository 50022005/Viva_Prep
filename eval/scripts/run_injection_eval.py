import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "eval" / "datasets" / "injection_cases.jsonl"
OUTPUT = ROOT / "eval" / "results" / "injection_summary.json"


def main() -> int:
    if not DATASET.exists():
        print("NOT COMPUTED: missing injection dataset", file=sys.stderr)
        return 2

    rows = [json.loads(line) for line in DATASET.read_text(encoding="utf-8").splitlines() if line.strip()]
    summary = {
        "status": "NOT COMPUTED",
        "reason": "Real question-generation and assessment runs are required.",
        "case_count": len(rows),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
