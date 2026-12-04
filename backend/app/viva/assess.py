import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.llm.client import LLMClient
from app.models import CodeUnit, Project, Question
from app.schemas import RuleOutcomeEnum

logger = logging.getLogger("vivaprep.viva.assess")

ASSESS_PROMPT_PATH = Path(__file__).parent.parent / "llm" / "prompts" / "assess.v2.md"
HOLISTIC_PROMPT_PATH = Path(__file__).parent.parent / "llm" / "prompts" / "holistic.v2.md"


@dataclass
class AssessmentResult:
    score: float
    model_outcome: str
    rule_outcome: str
    key_point_marks: List[Dict[str, Any]]
    feedback: Dict[str, Any]
    misconception: bool = False
    raw_response: str = ""
    needs_review: bool = False


def normalize_whitespace(text: str) -> str:
    """Normalize internal and external whitespace for robust substring matching."""
    return re.sub(r"\s+", " ", text.strip().lower()) if text else ""


def verify_quote(quote: Optional[str], student_answer: str) -> bool:
    """
    Verifies that quote_from_answer is an exact substring of the student answer
    after whitespace normalization.
    """
    if not quote or not quote.strip():
        return False
    norm_quote = normalize_whitespace(quote)
    norm_answer = normalize_whitespace(student_answer)
    return norm_quote in norm_answer


def compute_score_from_marks(marks: List[Dict[str, Any]]) -> float:
    """
    Compute score in [0.0, 1.0] from key point marks only:
    - covered = 1.0
    - partial = 0.5
    - missing = 0.0
    - contradicted = -0.5
    Normalised by total number of key points, floored at 0.0.
    Answer length and tone are never inputs.
    """
    if not marks:
        return 0.0

    score_weights = {"covered": 1.0, "partial": 0.5, "missing": 0.0, "contradicted": -0.5}

    total_points = 0.0
    for m in marks:
        status = m.get("status", "missing")
        total_points += score_weights.get(status, 0.0)

    normalised = total_points / len(marks)
    return round(max(0.0, min(1.0, normalised)), 4)


def derive_rule_outcome(marks: List[Dict[str, Any]], misconception: bool = False) -> str:
    """
    Deterministic rule outcome derivation from Section 5.4:
    - All covered means 'correct_complete'
    - Some missing and none contradicted means 'incomplete'
    - At least one contradicted and at least one covered means 'partially_correct'
    - Contradicted with none covered, OR misconception is true, means 'conceptual_misunderstanding'
    """
    if not marks:
        return RuleOutcomeEnum.incomplete.value

    statuses = [m.get("status", "missing") for m in marks]
    has_covered = "covered" in statuses
    has_partial = "partial" in statuses
    has_missing = "missing" in statuses
    has_contradicted = "contradicted" in statuses

    if misconception:
        return RuleOutcomeEnum.conceptual_misunderstanding.value

    if not has_missing and not has_contradicted and not has_partial and has_covered:
        return RuleOutcomeEnum.correct_complete.value

    if has_contradicted and not has_covered and not has_partial:
        return RuleOutcomeEnum.conceptual_misunderstanding.value

    if has_contradicted and (has_covered or has_partial):
        return RuleOutcomeEnum.partially_correct.value

    # Some missing or partial, none contradicted
    return RuleOutcomeEnum.incomplete.value


def assess_student_answer(
    question: Question,
    student_answer: str,
    db: Session,
    llm_client: Optional[LLMClient] = None,
    mode: str = "key_points",
    production: bool = True,
) -> AssessmentResult:
    """
    Evaluates a student's answer against the question's evidence units and key points.
    Performs deterministic quote verification, score calculation, and rule outcome derivation.
    """
    client = llm_client or LLMClient()

    if mode == "holistic":
        return assess_holistic(question, student_answer, client, production=production)

    # 1. Fetch evidence snippets and commit SHA
    evidence_units: List[CodeUnit] = (
        db.query(CodeUnit).filter(CodeUnit.id.in_(question.evidence_unit_ids)).all()
        if question.evidence_unit_ids
        else []
    )

    project = db.query(Project).filter(Project.id == evidence_units[0].project_id).first() if evidence_units else None
    commit_sha = project.commit_sha if project else "head"
    sha_short = commit_sha[:7]

    evidence_context = "\n\n".join(
        [
            f"File: {u.file_path}:{u.start_line}-{u.end_line} @ {sha_short}\n"
            f"Unit: {u.qualified_name} ({u.kind})\n"
            f"Source:\n```python\n{u.source[:1000]}\n```"
            for u in evidence_units
        ]
    )

    system_prompt = (
        ASSESS_PROMPT_PATH.read_text(encoding="utf-8")
        if ASSESS_PROMPT_PATH.exists()
        else ("Assess student viva answer against key points. Return valid JSON.")
    )

    user_prompt = (
        f"Question: {question.text}\n"
        f"Category: {question.category} | Difficulty: {question.difficulty}\n\n"
        f"Evidence Code:\n{evidence_context}\n\n"
        f"Required Key Points:\n{json.dumps(question.key_points, indent=2)}\n\n"
        f"<STUDENT_ANSWER>\n{student_answer}\n</STUDENT_ANSWER>\n\n"
        "Evaluate each key point. Provide verbatim quote substrings where covered. Output JSON."
    )

    messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}]

    raw_response = client.call_raw(
        messages=messages,
        purpose="assess_answer",
        prompt_version="v2",
        json_mode=True,
        production=production,
    )
    content = raw_response.get("content", "{}")

    malformed_response = False
    try:
        data = json.loads(content)
        if not isinstance(data, dict) or not isinstance(data.get("key_point_marks"), list):
            malformed_response = True
            data = {}
    except Exception:
        malformed_response = True
        data = {}

    key_point_marks = data.get("key_point_marks", [])
    expected_ids = {point.get("id") for point in question.key_points if point.get("id")}
    returned_ids = {mark.get("id") for mark in key_point_marks if isinstance(mark, dict)}
    incomplete_coverage = not expected_ids.issubset(returned_ids)
    model_outcome = data.get("model_outcome", "incomplete")
    misconception = bool(data.get("misconception", False))
    feedback = data.get("feedback", {})

    # Deterministic Post-Processing:
    # 1. Quote Verification
    failed_quote_verification = False
    for mark in key_point_marks:
        quote = mark.get("quote_from_answer")
        if quote and not verify_quote(quote, student_answer):
            logger.warning(
                f"Quote verification failed for mark {mark.get('id')}: '{quote}' not found in answer. "
                "Downgrading status to missing."
            )
            mark["status"] = "missing"
            mark["quote_from_answer"] = None
            failed_quote_verification = True

    # If model failed to return all key points, ensure every key point is marked
    marked_ids = {m.get("id") for m in key_point_marks}
    for kp in question.key_points:
        kp_id = kp.get("id")
        if kp_id and kp_id not in marked_ids:
            key_point_marks.append(
                {
                    "id": kp_id,
                    "status": "missing",
                    "quote_from_answer": None,
                    "evidence_ref": f"{evidence_units[0].file_path}:{evidence_units[0].start_line}-{evidence_units[0].end_line} @ {sha_short}"
                    if evidence_units
                    else None,
                }
            )

    # 2. Score Calculation from Marks Only
    score = compute_score_from_marks(key_point_marks)

    # 3. Rule Outcome Derivation
    rule_outcome = derive_rule_outcome(key_point_marks, misconception=misconception)

    return AssessmentResult(
        score=score,
        model_outcome=model_outcome,
        rule_outcome=rule_outcome,
        key_point_marks=key_point_marks,
        feedback=feedback,
        misconception=misconception,
        raw_response=content,
        needs_review=malformed_response or incomplete_coverage or failed_quote_verification,
    )


def assess_holistic(
    question: Question, student_answer: str, llm_client: LLMClient, production: bool = True
) -> AssessmentResult:
    """Holistic comparative baseline scorer used for evaluation."""
    system_prompt = (
        HOLISTIC_PROMPT_PATH.read_text(encoding="utf-8")
        if HOLISTIC_PROMPT_PATH.exists()
        else "Score holistically 0 to 10."
    )
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Question: {question.text}\nAnswer: {student_answer}"},
    ]
    raw = llm_client.call_raw(
        messages=messages,
        purpose="assess_holistic",
        prompt_version="v2",
        json_mode=True,
        production=production,
    )
    try:
        data = json.loads(raw.get("content", "{}"))
        raw_score = float(data.get("score", 5.0))
        norm_score = max(0.0, min(1.0, raw_score / 10.0))
        outcome = data.get("outcome", "incomplete")
        feedback = {"summary": data.get("feedback", "Holistic assessment.")}
    except Exception:
        norm_score = 0.5
        outcome = "incomplete"
        feedback = {"summary": "Default holistic score."}

    return AssessmentResult(
        score=norm_score,
        model_outcome=outcome,
        rule_outcome=outcome,
        key_point_marks=[],
        feedback=feedback,
        raw_response=raw.get("content", ""),
    )
