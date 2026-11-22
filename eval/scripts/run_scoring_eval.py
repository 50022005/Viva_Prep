import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHEET = ROOT / "eval" / "datasets" / "answer_rating_sheet.csv"
OUTPUT = ROOT / "eval" / "results" / "scoring_summary.json"


def main() -> int:
    if not SHEET.exists():
        print("NOT COMPUTED: missing answer rating sheet", file=sys.stderr)
        return 2

    with SHEET.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    if not rows:
        print("NOT COMPUTED: answer_rating_sheet.csv has no human labels", file=sys.stderr)
        return 2

    missing = [
        row.get("id")
        for row in rows
        if not row.get("rater1_outcome") or not row.get("rater2_outcome")
    ]
    if missing:
        print("NOT COMPUTED: missing rater labels for: " + ", ".join(str(v) for v in missing), file=sys.stderr)
        return 2

    print("NOT COMPUTED: implementation run metrics are not yet available")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
