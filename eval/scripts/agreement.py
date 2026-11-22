import argparse
import json
import sys
from pathlib import Path
from typing import List

from common import EVALUATION_ERRORS, ROOT, read_csv, write_json
from metrics import spearman, weighted_kappa

OUTPUT = ROOT / "eval" / "results" / "agreement_summary.json"


def _number_values(rows: List[dict], column: str) -> List[float]:
    try:
        return [float(row[column]) for row in rows]
    except (KeyError, ValueError) as exc:
        raise ValueError(f"Column {column!r} must contain numeric ratings for every row") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute weighted kappa and Spearman for two rating columns.")
    parser.add_argument("--sheet", type=Path, required=True)
    parser.add_argument("--left", required=True, help="First rater column")
    parser.add_argument("--right", required=True, help="Second rater column")
    parser.add_argument(
        "--ordinal",
        action="store_true",
        help="Treat ratings as ordered categorical values.",
    )
    parser.add_argument("--labels", help="Comma-separated category order for ordinal ratings.")
    args = parser.parse_args()
    path = args.sheet if args.sheet.is_absolute() else ROOT / args.sheet
    try:
        rows = read_csv(path)
        if not rows:
            raise ValueError("Rating sheet is empty")
        incomplete = [
            row.get("id", str(i)) for i, row in enumerate(rows) if not row.get(args.left) or not row.get(args.right)
        ]
        if incomplete:
            result = {
                "status": "AWAITING_HUMAN_LABELS",
                "rating_count": len(rows),
                "missing_ids": incomplete,
                "metrics": {},
            }
            write_json(OUTPUT, result)
            print("NOT COMPUTED: rating columns are incomplete.", file=sys.stderr)
            return 2
        if args.ordinal:
            left = [row[args.left].strip() for row in rows]
            right = [row[args.right].strip() for row in rows]
            labels = (
                [label.strip() for label in args.labels.split(",")] if args.labels else sorted(set(left) | set(right))
            )
            if len(labels) != len(set(labels)):
                raise ValueError("--labels must not contain duplicate categories")
            kappa = weighted_kappa(left, right, labels)
            numeric_left = [float(labels.index(value)) for value in left]
            numeric_right = [float(labels.index(value)) for value in right]
        else:
            numeric_left = _number_values(rows, args.left)
            numeric_right = _number_values(rows, args.right)
            min_value = min(numeric_left + numeric_right)
            max_value = max(numeric_left + numeric_right)
            labels = list(range(int(min_value), int(max_value) + 1))
            kappa = weighted_kappa(numeric_left, numeric_right, labels)
        result = {
            "status": "COMPUTED",
            "sheet": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
            "left_column": args.left,
            "right_column": args.right,
            "rating_count": len(rows),
            "weighted_cohen_kappa": kappa,
            "spearman": spearman(numeric_left, numeric_right),
        }
        write_json(OUTPUT, result)
        print(json.dumps(result, indent=2))
        return 0
    except EVALUATION_ERRORS as exc:
        write_json(OUTPUT, {"status": "FAILED", "error": str(exc)})
        print(f"Agreement calculation failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
