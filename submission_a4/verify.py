"""Verification checks for VivaPrep Assignment 4 submission_a4/."""
from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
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


def check_numbers_and_eval() -> list[str]:
    issues: list[str] = []
    required = [
        "functional.json",
        "retrieval_dev_summary.json",
        "question_quality_summary.json",
        "perf_summary.json",
        "injection_summary.json",
    ]
    for f in required:
        if not (ROOT / "eval" / "results" / f).exists():
            issues.append(f"Missing eval/results/{f}")

    if not issues:
        func = json.loads((ROOT / "eval" / "results" / "functional.json").read_text(encoding="utf-8"))
        perf = json.loads((ROOT / "eval" / "results" / "perf_summary.json").read_text(encoding="utf-8"))
        paper_tex = (SUB / "paper" / "main.tex").read_text(encoding="utf-8")
        if f"{func['passed_case_count']}/{func['case_count']}" not in paper_tex:
            issues.append("Functional pass count mismatch in paper/main.tex")
        if str(perf["total_equivalent_cost_usd"]) not in paper_tex:
            issues.append("Perf cost mismatch in paper/main.tex")
    return issues


def check_pdfs_and_render_previews() -> list[str]:
    issues: list[str] = []
    pdfs = [
        "01_Demo_Paper.pdf",
        "02_Product_Evaluation_Report.pdf",
        "08_AI_Tool_Declaration.pdf",
        "09_Self_Evaluation.pdf",
    ]
    preview_dir = SUB / ".preview"
    preview_dir.mkdir(exist_ok=True)
    for name in pdfs:
        p = SUB / name
        if not p.exists():
            issues.append(f"Missing compiled PDF: {name}")
            continue
        if shutil.which("pdfinfo"):
            out = subprocess.check_output(["pdfinfo", str(p)], text=True)
            m = re.search(r"Pages:\s+(\d+)", out)
            if m and name == "01_Demo_Paper.pdf":
                pages = int(m.group(1))
                if not (4 <= pages <= 6):
                    issues.append(f"01_Demo_Paper.pdf page count {pages} outside 4-6")
        if shutil.which("pdftoppm"):
            stem = preview_dir / p.stem
            subprocess.run(["pdftoppm", "-png", "-r", "100", str(p), str(stem)], check=True)
    return issues


def scan_todos() -> list[str]:
    hits: list[str] = []
    for path in sorted(SUB.rglob("*")):
        if ".preview" in path.parts:
            continue
        if path.is_file() and path.suffix in {".md", ".tex", ".html", ".yaml", ".txt"}:
            for idx, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                if "[TODO" in line:
                    hits.append(f"{path.relative_to(SUB)}:{idx}: {line.strip()}")
    return hits


def main() -> None:
    issues = check_references() + check_numbers_and_eval() + check_pdfs_and_render_previews()
    todos = scan_todos()
    print(f"Verification issues: {len(issues)}")
    for i in issues:
        print(f"  - {i}")
    print(f"Remaining [TODO] markers: {len(todos)}")
    for t in todos[:10]:
        print(f"  - {t}")
    if len(todos) > 10:
        print(f"  ... and {len(todos) - 10} more")


if __name__ == "__main__":
    main()
