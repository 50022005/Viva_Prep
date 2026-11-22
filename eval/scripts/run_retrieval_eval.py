import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "eval" / "datasets" / "retrieval_test.jsonl"
OUTPUT = ROOT / "eval" / "results" / "retrieval_summary.json"


def main() -> int:
    if not DATASET.exists():
        print("NOT COMPUTED: missing eval/datasets/retrieval_test.jsonl", file=sys.stderr)
        return 2

    rows = []
    for line in DATASET.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))

    unlabeled = [row["id"] for row in rows if not row.get("evidence_unit_ids")]
    if unlabeled:
        print(
            "NOT COMPUTED: human retrieval labels missing for: " + ", ".join(unlabeled),
            file=sys.stderr,
        )
        return 2

    summary = {
        "status": "NOT COMPUTED",
        "reason": "Retrieval execution requires indexed pinned repositories.",
        "query_count": len(rows),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
