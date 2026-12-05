"""Verification checks for VivaPrep Assignment 4 submission_a4/."""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUB = Path(__file__).resolve().parent


def check_references() -> list[str]:
    ref_csv = SUB / "paper" / "reference_check.csv"
    bib_file = SUB / "paper" / "references.bib"
    issues: list[str] = []
    verified_keys: set[str] = set()
    with ref_csv.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("status", "").strip().lower() == "verified":
                verified_keys.add(row["key"].strip())
            else:
                issues.append(f"Unverified reference in CSV: {row.get('key')}")

    tex = (SUB / "paper" / "main.tex").read_text(encoding="utf-8")
    cited = set(re.findall(r"\\cite\{([^}]+)\}", tex))
    for group in cited:
        for key in group.split(","):
            k = key.strip()
            if k not in verified_keys:
                issues.append(f"Cited key not verified: {k}")

    bib_text = bib_file.read_text(encoding="utf-8")
    for k in verified_keys:
        if k not in bib_text:
            issues.append(f"Verified key missing from references.bib: {k}")
    return issues


def scan_todos() -> list[str]:
    hits: list[str] = []
    for path in sorted(SUB.rglob("*")):
        if path.is_file() and path.suffix in {".md", ".tex", ".html", ".yaml", ".txt"}:
            for idx, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                if "[TODO" in line:
                    hits.append(f"{path.relative_to(SUB)}:{idx}: {line.strip()}")
    return hits


def check_eval_json_presence() -> list[str]:
    required = [
        "functional.json",
        "retrieval_dev_summary.json",
        "question_quality_summary.json",
        "perf_summary.json",
        "injection_summary.json",
    ]
    missing = [f for f in required if not (ROOT / "eval" / "results" / f).exists()]
    return [f"Missing eval/results/{m}" for m in missing]


def main() -> None:
    issues = check_references() + check_eval_json_presence()
    todos = scan_todos()
    print(f"Reference & eval issues: {len(issues)}")
    for i in issues:
        print(f"  - {i}")
    print(f"Remaining [TODO] markers: {len(todos)}")
    for t in todos[:15]:
        print(f"  - {t}")
    if len(todos) > 15:
        print(f"  ... and {len(todos) - 15} more")


if __name__ == "__main__":
    main()

