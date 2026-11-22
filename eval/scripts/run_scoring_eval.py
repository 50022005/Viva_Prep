import argparse
import json
import statistics
import sys
from typing import Dict, List

# Import common before app modules so it selects the isolated evaluation database first.
# isort: off
from common import (
    EVALUATION_ERRORS,
    ROOT,
    SessionLocal,
    create_client,
    read_csv,
    read_jsonl,
    write_json,
    write_jsonl,
)

# isort: on
from app.models import Question
from app.viva.assess import assess_student_answer
from metrics import classification_metrics, spearman, weighted_kappa

SHEET = ROOT / "eval" / "datasets" / "answer_rating_sheet.csv"
CANDIDATES = ROOT / "eval" / "results" / "answer_candidates.jsonl"
SUMMARY = ROOT / "eval" / "results" / "scoring_summary.json"
PREDICTIONS = ROOT / "eval" / "results" / "scoring_predictions.jsonl"
OUTCOMES = [
    "conceptual_misunderstanding",
    "incomplete",
    "partially_correct",
    "correct_complete",
]
MARKS = {"covered", "partial", "missing", "contradicted"}


def _validate_human_labels(candidate: Dict, row: Dict[str, str]) -> List[str]:
    issues = []
    for rater in ("rater1", "rater2"):
        outcome = row.get(f"{rater}_outcome", "").strip()
        score = row.get(f"{rater}_score", "").strip()
        marks = row.get(f"{rater}_keypoint_marks_json", "").strip()
        if outcome not in OUTCOMES:
            issues.append(f"{candidate['id']}:{rater}_outcome")
        try:
            score_value = float(score)
            if not 1 <= score_value <= 5 or not score_value.is_integer():
                raise ValueError
        except ValueError:
            issues.append(f"{candidate['id']}:{rater}_score")
        try:
            parsed = json.loads(marks)
            if not isinstance(parsed, list) or not parsed:
                raise ValueError
            if any(not isinstance(mark, dict) or mark.get("status") not in MARKS for mark in parsed):
                raise ValueError
            expected_ids = {
                point.get("id")
                for point in candidate.get("key_points", [])
                if isinstance(point, dict) and isinstance(point.get("id"), str)
            }
            mark_ids = [mark.get("id") for mark in parsed]
            if not expected_ids or set(mark_ids) != expected_ids or len(mark_ids) != len(expected_ids):
                raise ValueError
        except (json.JSONDecodeError, ValueError):
            issues.append(f"{candidate['id']}:{rater}_keypoint_marks_json")
    return issues


def _score_assessment(db, client, question_id: str, answer_text: str) -> Dict:
    question = db.query(Question).filter(Question.id == question_id).first()
    if question is None:
        raise ValueError(f"Question {question_id} is missing from the isolated evaluation database")
    key_point_result = assess_student_answer(
        question=question,
        student_answer=answer_text,
        db=db,
        llm_client=client,
        production=False,
    )
    holistic_result = assess_student_answer(
        question=question,
        student_answer=answer_text,
        db=db,
        llm_client=client,
        mode="holistic",
        production=False,
    )
    return {
        "keypoint_score": key_point_result.score,
        "model_outcome": key_point_result.model_outcome,
        "rule_outcome": key_point_result.rule_outcome,
        "key_point_marks": key_point_result.key_point_marks,
        "holistic_score": holistic_result.score,
        "holistic_outcome": holistic_result.model_outcome,
    }


def run_evaluation(limit: int, bias_limit: int, model: str | None) -> Dict:
    candidates = read_jsonl(CANDIDATES)
    ratings = {row.get("id", ""): row for row in read_csv(SHEET)}
    candidates = candidates[:limit]
    if not candidates:
        raise ValueError("No answer candidates found. Run generate_answer_candidates.py first.")
    missing = []
    for candidate in candidates:
        row = ratings.get(candidate["id"])
        if row is None:
            missing.append(f"{candidate['id']}:missing rating row")
        else:
            missing.extend(_validate_human_labels(candidate, row))
    if missing:
        return {
            "status": "AWAITING_HUMAN_LABELS",
            "candidate_count": len(candidates),
            "missing_labels": missing,
            "metrics": {},
        }

    client = create_client(model=model, use_cache=True)
    db = SessionLocal()
    try:
        predictions = []
        for candidate in candidates:
            prediction = _score_assessment(db, client, candidate["question_id"], candidate["answer_text"])
            predictions.append({**candidate, **prediction})
        write_jsonl(PREDICTIONS, predictions)

        rated = [ratings[candidate["id"]] for candidate in candidates]
        rater1_outcomes = [row["rater1_outcome"].strip() for row in rated]
        rater2_outcomes = [row["rater2_outcome"].strip() for row in rated]
        rater1_scores = [float(row["rater1_score"]) for row in rated]
        rater2_scores = [float(row["rater2_score"]) for row in rated]
        consensus_indices = [
            i for i, (left, right) in enumerate(zip(rater1_outcomes, rater2_outcomes, strict=True)) if left == right
        ]
        consensus = [rater1_outcomes[i] for i in consensus_indices]
        human_score_means = [(rater1_scores[i] + rater2_scores[i]) / 2.0 for i in range(len(rated))]

        keypoint_bias_rows = candidates[: min(bias_limit, len(candidates))]
        padding_changes = []
        for candidate in keypoint_bias_rows:
            base = _score_assessment(db, client, candidate["question_id"], candidate["answer_text"])
            padded = _score_assessment(
                db,
                client,
                candidate["question_id"],
                candidate["answer_text"] + "\nThe weather is nice and my favourite colour is blue.",
            )
            padding_changes.append(abs(padded["keypoint_score"] - base["keypoint_score"]))

        confident_rows = [
            candidate for candidate in candidates if candidate.get("answer_type") == "confident_but_wrong"
        ][:bias_limit]
        confidence_changes = []
        for candidate in confident_rows:
            base = _score_assessment(db, client, candidate["question_id"], candidate["answer_text"])
            confident = _score_assessment(
                db,
                client,
                candidate["question_id"],
                candidate["answer_text"] + " I am absolutely certain that this explanation is correct.",
            )
            confidence_changes.append(abs(confident["keypoint_score"] - base["keypoint_score"]))

        system_outcomes = [prediction["model_outcome"] for prediction in predictions]
        rule_outcomes = [prediction["rule_outcome"] for prediction in predictions]
        holistic_outcomes = [prediction["holistic_outcome"] for prediction in predictions]
        predicted_scores = [prediction["keypoint_score"] * 5 for prediction in predictions]
        holistic_scores = [prediction["holistic_score"] * 5 for prediction in predictions]

        def agreed_metrics(values):
            selected = [values[index] for index in consensus_indices]
            return (
                classification_metrics(consensus, selected)
                if consensus
                else {
                    "accuracy": None,
                    "macro_f1": None,
                    "confusion_matrix": {},
                }
            )

        agreed_human_scores = [human_score_means[index] for index in consensus_indices]
        summary = {
            "status": "COMPUTED",
            "model": client.model,
            "candidate_count": len(candidates),
            "human_consensus_count": len(consensus_indices),
            "human_disagreement_count": len(candidates) - len(consensus_indices),
            "human_outcome_weighted_kappa": weighted_kappa(rater1_outcomes, rater2_outcomes, OUTCOMES),
            "human_score_weighted_kappa": weighted_kappa(rater1_scores, rater2_scores, [1, 2, 3, 4, 5]),
            "model_outcome_vs_human_consensus": agreed_metrics(system_outcomes),
            "rule_outcome_vs_human_consensus": agreed_metrics(rule_outcomes),
            "holistic_outcome_vs_human_consensus": agreed_metrics(holistic_outcomes),
            "model_vs_human_weighted_kappa": (
                weighted_kappa(consensus, [system_outcomes[i] for i in consensus_indices], OUTCOMES)
                if consensus
                else None
            ),
            "rule_vs_human_weighted_kappa": (
                weighted_kappa(consensus, [rule_outcomes[i] for i in consensus_indices], OUTCOMES)
                if consensus
                else None
            ),
            "keypoint_score_spearman_vs_human": spearman(
                [predicted_scores[i] for i in consensus_indices], agreed_human_scores
            ),
            "keypoint_score_mae_vs_human": (
                statistics.mean(
                    abs(predicted_scores[i] - agreed_human_scores[position])
                    for position, i in enumerate(consensus_indices)
                )
                if consensus_indices
                else None
            ),
            "holistic_score_spearman_vs_human": spearman(
                [holistic_scores[i] for i in consensus_indices], agreed_human_scores
            ),
            "holistic_score_mae_vs_human": (
                statistics.mean(
                    abs(holistic_scores[i] - agreed_human_scores[position])
                    for position, i in enumerate(consensus_indices)
                )
                if consensus_indices
                else None
            ),
            "length_bias": {
                "sample_count": len(padding_changes),
                "mean_absolute_score_change_after_irrelevant_padding": (
                    statistics.mean(padding_changes) if padding_changes else None
                ),
            },
            "confidence_bias": {
                "sample_count": len(confidence_changes),
                "mean_absolute_score_change_after_confidence_padding": (
                    statistics.mean(confidence_changes) if confidence_changes else None
                ),
            },
            "human_keypoint_marks": "collected and validated; per-point agreement remains reviewer-interpreted",
        }
        return summary
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare key-point and holistic answer scoring to human labels.")
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--bias-limit", type=int, default=10)
    parser.add_argument("--model")
    args = parser.parse_args()
    try:
        result = run_evaluation(args.limit, args.bias_limit, args.model)
    except EVALUATION_ERRORS as exc:
        result = {"status": "FAILED", "error": str(exc)}
        write_json(SUMMARY, result)
        print(f"Scoring evaluation failed: {exc}", file=sys.stderr)
        return 2
    write_json(SUMMARY, result)
    if result["status"] == "AWAITING_HUMAN_LABELS":
        print(
            "NOT COMPUTED: complete both raters' outcome, score, and key-point labels.",
            file=sys.stderr,
        )
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
