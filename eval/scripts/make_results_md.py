import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "eval" / "results"
OUTPUT = ROOT / "docs" / "RESULTS.md"


def main() -> int:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# VivaPrep Evaluation Results",
        "",
        "Metrics in this file are generated only from JSON files under `eval/results/`.",
        "",
    ]
    found = False
    result_files = sorted(RESULTS.glob("*_summary.json"))
    functional_results = RESULTS / "functional.json"
    if functional_results.is_file():
        result_files.append(functional_results)

    for path in result_files:
        found = True
        data = json.loads(path.read_text(encoding="utf-8"))
        lines.extend(
            [f"## {path.stem}", "", "```json", json.dumps(data, indent=2), "```", ""]
        )
    if not found:
        lines.extend(["## Status", "", "AWAITING HUMAN LABELS / NO COMPLETED RUN.", ""])
    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(str(OUTPUT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
