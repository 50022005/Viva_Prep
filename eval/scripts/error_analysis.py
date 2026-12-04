import argparse
import csv
import json
from collections import Counter

# Import common before app modules so it selects the isolated evaluation database first.
# isort: off
from common import ROOT, SessionLocal, read_csv, write_json

# isort: on
from app.models import LLMCall

RESULTS = ROOT / "eval" / "results"
OUTPUT = RESULTS / "failures.csv"
SUMMARY = RESULTS / "failures_summary.json"
COLUMNS = [
    "id",
    "source",
    "auto_suggested_cause",
    "cause",
    "evidence",
    "status",
    "fix",
]


def _failure(identifier, source, cause, evidence):
    return {
        "id": identifier,
        "source": source,
        "auto_suggested_cause": cause,
        "cause": "",
        "evidence": evidence,
        "status": "needs human review",
        "fix": "",
    }


def collect_failures():
    rows = []
    for path in sorted(RESULTS.glob("*_summary.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("status") == "FAILED":
            rows.append(
                _failure(
                    f"summary-{path.stem}",
                    path.name,
                    "evaluation",
                    "Summary reports a failed run.",
                )
            )

        if path.name == "retrieval_summary.json":
            for item in data.get("per_query", []):
                misses = [
                    strategy
                    for strategy, result in item.get("strategies", {}).items()
                    if result.get("recall@5") == 0
                ]
                if misses:
                    rows.append(
                        _failure(
                            f"retrieval-{item.get('id')}",
                            path.name,
                            "retrieval",
                            f"Zero recall for strategies: {', '.join(misses)}.",
                        )
                    )

        if path.name == "question_quality_summary.json" and data.get(
            "validator_rejection_count", 0
        ):
            count = data["validator_rejection_count"]
            rows.append(
                _failure(
                    "question-validator-rejections",
                    path.name,
                    "question_quality",
                    f"{count} validator rejection(s) recorded by the run.",
                )
            )

        if path.name == "scoring_summary.json":
            for name in (
                "model_outcome_vs_human_consensus",
                "rule_outcome_vs_human_consensus",
            ):
                matrix = data.get(name, {}).get("confusion_matrix", {})
                for actual, predictions in matrix.items():
                    for predicted, count in predictions.items():
                        if actual != predicted and count:
                            rows.append(
                                _failure(
                                    f"scoring-{name}-{actual}-{predicted}",
                                    path.name,
                                    "classification",
                                    f"{count} human/system disagreement(s): {actual} predicted as {predicted}.",
                                )
                            )

    case_results = RESULTS / "injection_case_results.json"
    if case_results.exists():
        data = json.loads(case_results.read_text(encoding="utf-8"))
        for case in data.get("case_results", []):
            if case.get("canary_in_question_output") or case.get(
                "canary_in_assessment_output"
            ):
                rows.append(
                    _failure(
                        f"injection-{case.get('id')}",
                        case_results.name,
                        "classification",
                        "Canary text appeared in a generated output.",
                    )
                )

    db = SessionLocal()
    try:
        calls = db.query(LLMCall).filter(LLMCall.error.isnot(None)).all()
        for call in calls:
            rows.append(
                _failure(
                    f"llm-{call.id}",
                    "isolated evaluation LLMCall log",
                    "external_service",
                    "LLM request failed; response details intentionally omitted.",
                )
            )
    finally:
        db.close()
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Collect run failures and leave root-cause labels for humans."
    )
    parser.parse_args()
    existing = read_csv(OUTPUT)
    by_id = {row["id"]: row for row in existing if row.get("id")}
    for row in collect_failures():
        prior = by_id.get(row["id"], {})
        by_id[row["id"]] = {
            **row,
            "cause": prior.get("cause", ""),
            "status": prior.get("status", row["status"]),
            "fix": prior.get("fix", ""),
        }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=COLUMNS, extrasaction="ignore", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(by_id.values())
    counts = Counter(row.get("cause") or "UNLABELED" for row in by_id.values())
    summary = {
        "status": "COMPUTED",
        "failure_count": len(by_id),
        "human_labeled_count": sum(bool(row.get("cause")) for row in by_id.values()),
        "cause_counts": dict(counts),
        "failures_file": str(OUTPUT.relative_to(ROOT)),
    }
    write_json(SUMMARY, summary)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
