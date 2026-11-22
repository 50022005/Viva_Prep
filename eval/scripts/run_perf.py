import argparse
import json
import logging
import statistics
import sys
import time
import uuid
from collections import defaultdict
from typing import Dict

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
from app.models import LLMCall, Question, Turn
from app.retrieval import retrieve
from app.viva.assess import assess_student_answer
from app.viva.policy import decide_next_step, generate_followup_question
from app.viva.question_gen import generate_viva_question
from app.viva.report_gen import generate_session_report
from app.viva.topic_selector import select_next_topic
from metrics import percentile

SUMMARY = ROOT / "eval" / "results" / "perf_summary.json"
STRATEGIES = ("naive", "bm25", "hybrid", "hybrid_graph")


class EventCollector(logging.Handler):
    def __init__(self):
        super().__init__()
        self.fallbacks = 0

    def emit(self, record):
        if "falling back to deterministic template" in record.getMessage():
            self.fallbacks += 1


def _session_answer(question: Question) -> str:
    return " ".join(point.get("statement", "") for point in (question.key_points or []))


def run(runs: int, project_identifier: str, model: str | None) -> Dict:
    project = ensure_fixture_project() if project_identifier == "fixture" else None
    db = SessionLocal()
    try:
        if project is None:
            from common import resolve_project

            project = resolve_project(db, project_identifier)
        client = create_client(model=model, use_cache=False)
        stage_durations = defaultdict(list)
        measured_calls = []
        session_costs = []
        session_calls = []
        session_failures = []
        total_fallbacks = 0
        generation_logger = logging.getLogger("vivaprep.viva.question_gen")
        policy_logger = logging.getLogger("vivaprep.viva.policy")
        collector = EventCollector()
        generation_logger.addHandler(collector)
        policy_logger.addHandler(collector)

        try:
            for run_index in range(runs):
                prior_ids = {call.id for call in db.query(LLMCall).all()}
                session = create_session(db, project.id, max_questions=1)

                for strategy in STRATEGIES:
                    started = time.perf_counter()
                    retrieve(
                        project.id,
                        "explain implementation behavior",
                        k=5,
                        strategy=strategy,
                        db=db,
                    )
                    stage_durations[f"retrieval_{strategy}"].append((time.perf_counter() - started) * 1000)

                started = time.perf_counter()
                target, category = select_next_topic(project.id, session.id, db)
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
                stage_durations["question_generation"].append((time.perf_counter() - started) * 1000)
                last_turn = None

                for turn_index in range(3):
                    started = time.perf_counter()
                    answer = _session_answer(question)
                    assessment = assess_student_answer(
                        question,
                        answer,
                        db,
                        llm_client=client,
                        production=False,
                    )
                    stage_durations["assessment"].append((time.perf_counter() - started) * 1000)
                    turn = Turn(
                        id=str(uuid.uuid4()),
                        session_id=session.id,
                        question_id=question.id,
                        parent_turn_id=last_turn.id if last_turn else None,
                        answer_text=answer,
                        key_point_marks=assessment.key_point_marks,
                        model_outcome=assessment.model_outcome,
                        rule_outcome=assessment.rule_outcome,
                        score=assessment.score,
                        feedback=assessment.feedback,
                    )
                    db.add(turn)
                    db.commit()
                    db.refresh(turn)
                    last_turn = turn

                    started = time.perf_counter()
                    action = decide_next_step(session, turn, db)
                    stage_durations["policy"].append((time.perf_counter() - started) * 1000)
                    if action.end_session:
                        session.status = "completed"
                        db.commit()
                        break
                    if turn_index == 2:
                        session.status = "completed"
                        db.commit()
                        break

                    started = time.perf_counter()
                    question = generate_followup_question(
                        session=session,
                        action=action,
                        parent_turn=turn,
                        db=db,
                        llm_client=client,
                        production=False,
                    )
                    stage_durations["followup_generation"].append((time.perf_counter() - started) * 1000)

                started = time.perf_counter()
                generate_session_report(session.id, db)
                stage_durations["report"].append((time.perf_counter() - started) * 1000)
                new_calls = [call for call in db.query(LLMCall).all() if call.id not in prior_ids]
                measured_calls.extend(new_calls)
                session_calls.append(len(new_calls))
                session_costs.append(sum(call.cost_usd for call in new_calls))
                session_failures.append(sum(bool(call.error) for call in new_calls))
                total_fallbacks = collector.fallbacks
                print(f"Completed synthetic session {run_index + 1}/{runs}")
        finally:
            generation_logger.removeHandler(collector)
            policy_logger.removeHandler(collector)

        calls_by_purpose = defaultdict(list)
        for call in measured_calls:
            if call.model == client.model:
                calls_by_purpose[call.purpose].append(call)
        summary = {
            "status": "COMPUTED",
            "project": project.name,
            "model": client.model,
            "session_count": runs,
            "component_latency_ms": {
                name: {
                    "sample_count": len(values),
                    "median": statistics.median(values),
                    "p95": percentile(values, 95),
                }
                for name, values in sorted(stage_durations.items())
            },
            "llm_latency_ms_by_purpose": {
                purpose: {
                    "sample_count": len(records),
                    "median": statistics.median(call.latency_ms for call in records),
                    "p95": percentile([call.latency_ms for call in records], 95),
                    "errors": sum(bool(call.error) for call in records),
                }
                for purpose, records in sorted(calls_by_purpose.items())
            },
            "total_llm_calls": sum(session_calls),
            "average_llm_calls_per_session": statistics.mean(session_calls) if session_calls else None,
            "total_equivalent_cost_usd": round(sum(session_costs), 8),
            "average_equivalent_cost_per_session_usd": (
                round(statistics.mean(session_costs), 8) if session_costs else None
            ),
            "llm_failure_rate": (sum(session_failures) / sum(session_calls) if sum(session_calls) else 0.0),
            "question_fallback_count": total_fallbacks,
            "question_fallback_rate": total_fallbacks / runs if runs else None,
            "pricing_source": "Groq model prices configured in backend/app/config.py",
        }
        return summary
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Run synthetic viva sessions and report measured component latency.")
    parser.add_argument("--runs", type=int, default=20)
    parser.add_argument("--project", default="fixture")
    parser.add_argument("--model")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be at least one")
    try:
        result = run(args.runs, args.project, args.model)
    except EVALUATION_ERRORS as exc:
        write_json(SUMMARY, {"status": "FAILED", "error": str(exc)})
        print(f"Performance run failed: {exc}", file=sys.stderr)
        return 2
    write_json(SUMMARY, result)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
