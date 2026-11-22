import argparse
import json
import logging
import sys
import uuid

# Import common before app modules so it selects the isolated evaluation database first.
# isort: off
from common import (
    EVALUATION_ERRORS,
    ROOT,
    SessionLocal,
    create_client,
    create_session,
    read_csv,
    read_jsonl,
    write_csv,
    write_json,
    write_jsonl,
)

# isort: on
from app.models import CodeUnit, Question, Turn
from app.viva.policy import NextAction, generate_followup_question
from metrics import spearman, weighted_kappa

CANDIDATES = ROOT / "eval" / "results" / "question_candidates.jsonl"
OUTPUT = ROOT / "eval" / "results" / "followup_candidates.jsonl"
SUMMARY = ROOT / "eval" / "results" / "followup_summary.json"
SHEET = ROOT / "eval" / "datasets" / "followup_rating_sheet.csv"
SHEET_COLUMNS = [
    "id",
    "rule_outcome",
    "weakness",
    "parent_question",
    "followup_text",
    "difficulty_change_expected",
    "evidence_refs",
    "rater1_relevance",
    "rater1_progression",
    "rater2_relevance",
    "rater2_progression",
]
SCENARIOS = (
    ("incomplete", "followup_probe", "Explain the omitted key point."),
    (
        "partially_correct",
        "followup_correction",
        "Correct the contradicted implementation claim.",
    ),
    (
        "conceptual_misunderstanding",
        "followup_foundational",
        "Clarify the foundational concept.",
    ),
)
RATING_DIMENSIONS = ("relevance", "progression")


class EventCollector(logging.Handler):
    def __init__(self):
        super().__init__()
        self.rejections = 0

    def emit(self, record):
        if "Question candidate rejected" in record.getMessage():
            self.rejections += 1


def _score_existing_ratings() -> dict:
    candidates = read_jsonl(OUTPUT)
    if not candidates:
        raise ValueError("No follow-up candidates found. Generate them before scoring ratings.")
    rows = {row.get("id", ""): row for row in read_csv(SHEET)}
    matched = [rows[candidate["id"]] for candidate in candidates if candidate["id"] in rows]
    required = [f"rater{rater}_{dimension}" for rater in (1, 2) for dimension in RATING_DIMENSIONS]
    complete = [row for row in matched if all(row.get(column) for column in required)]
    if not complete:
        return {
            "status": "AWAITING_HUMAN_LABELS",
            "candidate_count": len(candidates),
            "rated_count": 0,
        }
    dimensions = {}
    for dimension in RATING_DIMENSIONS:
        left = [int(row[f"rater1_{dimension}"]) for row in complete]
        right = [int(row[f"rater2_{dimension}"]) for row in complete]
        if any(value < 1 or value > 5 for value in left + right):
            raise ValueError("Follow-up ratings must be integers from 1 through 5")
        dimensions[dimension] = {
            "rater1_mean": sum(left) / len(left),
            "rater2_mean": sum(right) / len(right),
            "weighted_cohen_kappa": weighted_kappa(left, right, [1, 2, 3, 4, 5]),
            "spearman": spearman(left, right),
        }
    return {
        "status": "COMPUTED",
        "candidate_count": len(candidates),
        "rated_count": len(complete),
        "dimensions": dimensions,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate adaptive follow-up candidates for human rating.")
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--model")
    parser.add_argument(
        "--score-only",
        action="store_true",
        help="Score existing ratings without model calls.",
    )
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be at least one")

    if args.score_only:
        try:
            result = _score_existing_ratings()
            summary = json.loads(SUMMARY.read_text(encoding="utf-8")) if SUMMARY.exists() else {}
            summary["status"] = (
                summary.get("status") if summary.get("status") == "CANDIDATES_GENERATED" else result["status"]
            )
            summary["human_ratings"] = result
            write_json(SUMMARY, summary)
            print(json.dumps(summary, indent=2))
            return 0 if result["status"] == "COMPUTED" else 2
        except EVALUATION_ERRORS as exc:
            write_json(SUMMARY, {"status": "FAILED", "error": str(exc)})
            print(f"Follow-up rating calculation failed: {exc}", file=sys.stderr)
            return 2

    questions = [
        row for row in read_jsonl(CANDIDATES) if row.get("mode") == "production_pipeline" and row.get("question_id")
    ]
    if not questions:
        print(
            "Run run_question_eval.py first to generate production questions.",
            file=sys.stderr,
        )
        return 2

    client = create_client(args.model, use_cache=True)
    db = SessionLocal()
    logger_target = logging.getLogger("vivaprep.viva.policy")
    collector = EventCollector()
    logger_target.addHandler(collector)
    exported = []
    rating_rows = {row["id"]: row for row in read_csv(SHEET) if row.get("id")}
    try:
        for index in range(args.limit):
            source = questions[index % len(questions)]
            original = db.query(Question).filter(Question.id == source["question_id"]).first()
            if original is None:
                raise RuntimeError(f"Question {source['question_id']} is missing; rerun question evaluation first")
            scenario, action_type, weakness = SCENARIOS[index % len(SCENARIOS)]
            session = create_session(db, original.session.project_id, max_questions=2)
            parent = Question(
                id=str(uuid.uuid4()),
                session_id=session.id,
                topic_id=original.topic_id,
                category=original.category,
                difficulty=original.difficulty,
                text=original.text,
                evidence_unit_ids=original.evidence_unit_ids,
                report_chunk_ids=original.report_chunk_ids,
                key_points=original.key_points,
                prompt_version=original.prompt_version,
                model=original.model,
            )
            db.add(parent)
            db.commit()
            marks = [
                {
                    "id": point.get("id"),
                    "status": "missing" if scenario == "incomplete" else "contradicted",
                }
                for point in (parent.key_points or [])
            ]
            if scenario == "partially_correct" and marks:
                marks[0]["status"] = "covered"
            turn = Turn(
                id=str(uuid.uuid4()),
                session_id=session.id,
                question_id=parent.id,
                answer_text=f"Controlled evaluation scenario: {weakness}",
                key_point_marks=marks,
                model_outcome=scenario,
                rule_outcome=scenario,
                score=0.0,
                feedback={},
            )
            db.add(turn)
            db.commit()
            action = NextAction(
                action_type=action_type,
                target_unit_id=parent.topic_id,
                target_category=parent.category,
                target_difficulty=parent.difficulty,
                follow_up_reason=weakness,
                unmet_key_points=[
                    {"id": point.get("id"), "statement": point.get("statement")}
                    for point in parent.key_points or []
                    if point.get("id")
                ],
            )
            followup = generate_followup_question(
                session=session,
                action=action,
                parent_turn=turn,
                db=db,
                llm_client=client,
                production=False,
            )
            identifier = f"followup-{followup.id}"
            evidence_units = db.query(CodeUnit).filter(CodeUnit.id.in_(followup.evidence_unit_ids or [])).all()
            references = [f"{unit.file_path}:{unit.start_line}-{unit.end_line}" for unit in evidence_units]
            row = {
                "id": identifier,
                "rule_outcome": scenario,
                "weakness": weakness,
                "parent_question": parent.text,
                "followup_text": followup.text,
                "difficulty_change_expected": ("lower" if scenario == "conceptual_misunderstanding" else "same"),
                "evidence_refs": json.dumps(references),
            }
            old = rating_rows.get(identifier, {})
            rating_rows[identifier] = {
                **old,
                **row,
                **{column: old.get(column, "") for column in SHEET_COLUMNS[7:]},
            }
            exported.append(
                {
                    **row,
                    "question_id": followup.id,
                    "session_id": followup.session_id,
                    "topic_id": followup.topic_id,
                    "category": followup.category,
                    "difficulty": followup.difficulty,
                    "key_points": followup.key_points,
                    "evidence_unit_ids": followup.evidence_unit_ids,
                    "model": client.model,
                    "source_case": "controlled_synthetic",
                }
            )
        write_jsonl(OUTPUT, exported)
        current_ids = {row["id"] for row in exported}
        rating_rows = {
            identifier: row
            for identifier, row in rating_rows.items()
            if identifier in current_ids or any(row.get(column) for column in SHEET_COLUMNS[7:])
        }
        write_csv(SHEET, SHEET_COLUMNS, rating_rows.values())
        summary = {
            "status": "CANDIDATES_GENERATED",
            "candidate_count": len(exported),
            "model": client.model,
            "validator_rejection_count": collector.rejections,
            "human_ratings": "AWAITING HUMAN LABELS",
            "candidate_file": str(OUTPUT.relative_to(ROOT)),
            "rating_sheet": str(SHEET.relative_to(ROOT)),
        }
        write_json(SUMMARY, summary)
        print(json.dumps(summary, indent=2))
        return 0
    except EVALUATION_ERRORS as exc:
        write_json(SUMMARY, {"status": "FAILED", "error": str(exc)})
        print(f"Follow-up candidate generation failed: {exc}", file=sys.stderr)
        return 2
    finally:
        logger_target.removeHandler(collector)
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
