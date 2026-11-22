import argparse
import sys
import time
from pathlib import Path
from typing import Dict, List

from common import (
    EVALUATION_ERRORS,
    ROOT,
    SessionLocal,
    ensure_fixture_project,
    find_unit,
    read_jsonl,
    resolve_project,
    write_json,
)
from metrics import aggregate_dicts, retrieval_metrics

STRATEGIES = ("naive", "bm25", "hybrid", "hybrid_graph")
OUTPUT = ROOT / "eval" / "results" / "retrieval_summary.json"


def _dataset_path(split: str) -> Path:
    if split == "dev":
        return ROOT / "eval" / "datasets" / "dev" / "retrieval_dev.jsonl"
    return ROOT / "eval" / "datasets" / "retrieval_test.jsonl"


def run_evaluation(dataset_path: Path, split: str, k: int) -> Dict:
    rows = read_jsonl(dataset_path)
    if not rows:
        raise ValueError(f"No retrieval examples found in {dataset_path}")

    missing = [
        row.get("id", f"row-{index}")
        for index, row in enumerate(rows, start=1)
        if not row.get("evidence_unit_ids") and not row.get("gold_unit_names")
    ]
    if missing:
        return {
            "status": "AWAITING_HUMAN_LABELS",
            "split": split,
            "dataset": str(dataset_path.relative_to(ROOT)) if dataset_path.is_relative_to(ROOT) else str(dataset_path),
            "example_count": len(rows),
            "unlabeled_example_ids": missing,
            "metrics": {},
        }

    strategy_metrics: Dict[str, List[Dict[str, float]]] = {name: [] for name in STRATEGIES}
    latencies: Dict[str, List[float]] = {name: [] for name in STRATEGIES}
    per_query = []

    from app.retrieval import retrieve

    db = SessionLocal()
    try:
        for row in rows:
            project = ensure_fixture_project() if row.get("repo") == "fixture" else resolve_project(db, row.get("repo"))
            gold_ids = list(row.get("evidence_unit_ids") or [])
            for name in row.get("gold_unit_names", []):
                unit = find_unit(db, project.id, name)
                if unit is None:
                    raise ValueError(f"Unknown gold unit {name!r} in example {row.get('id')}")
                gold_ids.append(unit.id)
            if not gold_ids:
                raise ValueError(f"Example {row.get('id')} has no resolved relevant evidence IDs")

            item_result = {
                "id": row.get("id"),
                "gold_evidence_unit_ids": gold_ids,
                "strategies": {},
            }
            for strategy in STRATEGIES:
                started = time.perf_counter()
                evidence = retrieve(
                    project_id=project.id,
                    query=row["query"],
                    k=k,
                    strategy=strategy,
                    db=db,
                )
                latency_ms = (time.perf_counter() - started) * 1000.0
                values = retrieval_metrics([item.unit_id for item in evidence], gold_ids, k=k)
                strategy_metrics[strategy].append(values)
                latencies[strategy].append(latency_ms)
                item_result["strategies"][strategy] = {
                    **values,
                    "latency_ms": round(latency_ms, 3),
                    "ranked_unit_ids": [item.unit_id for item in evidence],
                }
            per_query.append(item_result)
    finally:
        db.close()

    return {
        "status": "COMPUTED",
        "split": split,
        "dataset": str(dataset_path.relative_to(ROOT)) if dataset_path.is_relative_to(ROOT) else str(dataset_path),
        "label_source": sorted({row.get("label_source", "human_verified") for row in rows}),
        "example_count": len(rows),
        "target_test_examples": 50 if split == "test" else None,
        "metrics": {
            strategy: {
                **aggregate_dicts(values),
                "mean_latency_ms": sum(latencies[strategy]) / len(latencies[strategy]),
            }
            for strategy, values in strategy_metrics.items()
        },
        "per_query": per_query,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate retrieval metrics on labeled JSONL queries.")
    parser.add_argument("--split", choices=("dev", "test"), default="test")
    parser.add_argument("--dataset", type=Path)
    parser.add_argument("-k", type=int, default=5)
    args = parser.parse_args()
    dataset = args.dataset or _dataset_path(args.split)
    output = ROOT / "eval" / "results" / "retrieval_dev_summary.json" if args.split == "dev" else OUTPUT

    try:
        result = run_evaluation(dataset, args.split, args.k)
    except EVALUATION_ERRORS as exc:
        write_json(output, {"status": "FAILED", "error": str(exc)})
        print(f"Retrieval evaluation failed: {exc}", file=sys.stderr)
        return 2
    write_json(output, result)
    if result["status"] == "AWAITING_HUMAN_LABELS":
        print(
            f"NOT COMPUTED: human retrieval labels are incomplete; see {output.name}.",
            file=sys.stderr,
        )
        return 2
    print(f"Computed {args.split} retrieval metrics for {result['example_count']} examples.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
