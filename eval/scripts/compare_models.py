import argparse
import json
import logging
import statistics
import sys
import time
from collections import defaultdict
from typing import Dict, List

# Import common before app modules so it selects the isolated evaluation database first.
# isort: off
from common import (
    EVALUATION_ERRORS,
    ROOT,
    SessionLocal,
    create_client,
    create_session,
    ensure_fixture_project,
    write_json,
)

# isort: on
from app.models import LLMCall
from app.viva.assess import assess_student_answer
from app.viva.question_gen import generate_viva_question
from app.viva.topic_selector import select_next_topic
from app.viva.validators import QuestionCandidate, validate_question

SUMMARY = ROOT / "eval" / "results" / "model_comparison_summary.json"


class EventCollector(logging.Handler):
    def __init__(self):
        super().__init__()
        self.rejections = 0
        self.fallbacks = 0

    def emit(self, record):
        message = record.getMessage()
        if "Question candidate rejected" in message:
            self.rejections += 1
        if "falling back to deterministic template" in message:
            self.fallbacks += 1


def _outcome_summary(records: List[Dict]) -> Dict:
    if not records:
        return {
            "question_valid_rate": None,
            "mean_keypoint_score": None,
            "mean_holistic_score": None,
        }
    return {
        "question_valid_rate": sum(row["question_valid"] for row in records) / len(records),
        "mean_keypoint_score": statistics.mean(row["keypoint_score"] for row in records),
        "mean_holistic_score": statistics.mean(row["holistic_score"] for row in records),
        "rule_outcomes": {
            outcome: sum(row["rule_outcome"] == outcome for row in records)
            for outcome in sorted({row["rule_outcome"] for row in records})
        },
    }


def run(limit: int, project_identifier: str, models: List[str]) -> Dict:
    project = ensure_fixture_project() if project_identifier == "fixture" else None
    db = SessionLocal()
    logger_target = logging.getLogger("vivaprep.viva.question_gen")
    results = {}
    try:
        if project is None:
            from common import resolve_project

            project = resolve_project(db, project_identifier)
        for model in models:
            client = create_client(model=model, use_cache=False)
            session = create_session(db, project.id, max_questions=limit)
            collector = EventCollector()
            logger_target.addHandler(collector)
            prior_call_ids = {call.id for call in db.query(LLMCall).all()}
            records = []
            component_latencies = defaultdict(list)
            try:
                for _ in range(limit):
                    target, category = select_next_topic(project.id, session.id, db)
                    start = time.perf_counter()
                    question = generate_viva_question(
                        project_id=project.id,
                        session_id=session.id,
                        target_unit=target,
                        category=category,
                        difficulty=session.difficulty,
                        db=db,
                        llm_client=client,
                        production=False,
                    )
                    component_latencies["question_generation"].append((time.perf_counter() - start) * 1000)
                    candidate = QuestionCandidate(
                        category=question.category,
                        difficulty=question.difficulty,
                        question=question.text,
                        evidence_unit_ids=question.evidence_unit_ids,
                        report_chunk_ids=question.report_chunk_ids or [],
                        key_points=question.key_points or [],
                    )
                    validation = validate_question(candidate, project.id, None, db)
                    answer = " ".join(point.get("statement", "") for point in (question.key_points or []))
                    start = time.perf_counter()
                    keypoint = assess_student_answer(question, answer, db, llm_client=client, production=False)
                    holistic = assess_student_answer(
                        question,
                        answer,
                        db,
                        llm_client=client,
                        mode="holistic",
                        production=False,
                    )
                    component_latencies["assessment_pair"].append((time.perf_counter() - start) * 1000)
                    records.append(
                        {
                            "question_valid": validation.valid,
                            "rule_outcome": keypoint.rule_outcome,
                            "model_outcome": keypoint.model_outcome,
                            "keypoint_score": keypoint.score,
                            "holistic_score": holistic.score,
                        }
                    )
                calls = [call for call in db.query(LLMCall).all() if call.id not in prior_call_ids]
                relevant_calls = [call for call in calls if call.model == model]
                errors = [call for call in relevant_calls if call.error]
                results[model] = {
                    "status": "COMPUTED",
                    "sample_count": len(records),
                    "automatic_metrics": _outcome_summary(records),
                    "component_latency_ms": {
                        name: {
                            "sample_count": len(values),
                            "mean": statistics.mean(values),
                            "median": statistics.median(values),
                        }
                        for name, values in sorted(component_latencies.items())
                    },
                    "llm_call_count": len(relevant_calls),
                    "input_tokens": sum(call.input_tokens for call in relevant_calls),
                    "output_tokens": sum(call.output_tokens for call in relevant_calls),
                    "equivalent_cost_usd": round(sum(call.cost_usd for call in relevant_calls), 8),
                    "failed_attempt_count": len(errors),
                    "rate_limit_retry_attempt_count": sum(
                        "429" in (call.error or "") or "rate limit" in (call.error or "").lower() for call in errors
                    ),
                    "validator_rejection_count": collector.rejections,
                    "fallback_count": collector.fallbacks,
                    "human_quality_ratings": "AWAITING HUMAN LABELS",
                }
            finally:
                logger_target.removeHandler(collector)
        return {
            "status": "COMPUTED_AUTOMATIC_METRICS",
            "project": project.name,
            "sample_count_per_model": limit,
            "models": results,
            "comparison_note": "Human-rated question and answer quality remain pending.",
        }
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare configured Groq models using identical viva fixtures.")
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--project", default="fixture")
    parser.add_argument("--large-model")
    parser.add_argument("--small-model")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be at least one")
    from app.config import settings

    models = [
        args.large_model or settings.LLM_MODEL,
        args.small_model or settings.LLM_MODEL_SMALL,
    ]
    try:
        result = run(args.limit, args.project, models)
    except EVALUATION_ERRORS as exc:
        write_json(SUMMARY, {"status": "FAILED", "error": str(exc), "models": models})
        print(f"Model comparison failed: {exc}", file=sys.stderr)
        return 2
    write_json(SUMMARY, result)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
