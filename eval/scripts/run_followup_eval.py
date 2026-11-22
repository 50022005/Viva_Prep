import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHEET = ROOT / "eval" / "datasets" / "followup_rating_sheet.csv"


def main() -> int:
    if not SHEET.exists():
        print("NOT COMPUTED: missing follow-up rating sheet", file=sys.stderr)
        return 2
    with SHEET.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        print("NOT COMPUTED: follow-up rating sheet has no human labels", file=sys.stderr)
        return 2
    print("NOT COMPUTED: follow-up quality run is not complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
