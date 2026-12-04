import json
import logging
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.llm.client import LLMClient
from app.models import CodeUnit, Edge, Question, SessionModel, Turn
from app.schemas import DifficultyEnum, RuleOutcomeEnum
from app.viva.question_gen import generate_fallback_template_question, generate_viva_question
from app.viva.topic_selector import select_next_topic
from app.viva.validators import QuestionCandidate, validate_question

logger = logging.getLogger("vivaprep.viva.policy")

FOLLOWUP_PROMPT_PATH = Path(__file__).parent.parent / "llm" / "prompts" / "followup_gen.v2.md"

DIFFICULTY_LEVELS = [
    DifficultyEnum.introductory.value,
    DifficultyEnum.intermediate.value,
    DifficultyEnum.advanced.value,
]


def raise_difficulty(current: str) -> str:
    """Raise difficulty by one level, capped at advanced."""
    idx = DIFFICULTY_LEVELS.index(current) if current in DIFFICULTY_LEVELS else 1
    return DIFFICULTY_LEVELS[min(idx + 1, len(DIFFICULTY_LEVELS) - 1)]


def lower_difficulty(current: str) -> str:
    """Lower difficulty by one level, floored at introductory."""
    idx = DIFFICULTY_LEVELS.index(current) if current in DIFFICULTY_LEVELS else 1
    return DIFFICULTY_LEVELS[max(idx - 1, 0)]


@dataclass
class NextAction:
    action_type: str  # new_topic | followup_probe | followup_correction | followup_foundational | end_session
    target_unit_id: Optional[str] = None
    target_category: str = "code_understanding"
    target_difficulty: str = "intermediate"
    follow_up_reason: Optional[str] = None
    unmet_key_points: List[Dict[str, Any]] = field(default_factory=list)
    hint_unit_id: Optional[str] = None
    end_session: bool = False


def decide_next_step(session: SessionModel, last_turn: Turn, db: Session) -> NextAction:
    """
    Pure deterministic adaptive policy adhering strictly to Section 5.5 rules:
    - correct_complete: raise difficulty one level or move to new topic
    - incomplete: follow-up probing only the missing key point(s)
    - partially_correct: follow-up asking for correction with neighboring unit hint
    - conceptual_misunderstanding: easier foundational question on concept
    - Limit: at most 2 follow-ups per topic, at most max_questions topics.
    """
    last_question = db.query(Question).filter(Question.id == last_turn.question_id).first()
    if not last_question:
        return NextAction(action_type="end_session", end_session=True)

    # 1. Count distinct topics covered in this session
    session_questions = db.query(Question).filter(Question.session_id == session.id).all()
    distinct_topic_ids = {q.topic_id for q in session_questions if q.topic_id}
    num_topics_so_far = len(distinct_topic_ids)

    # 2. Count follow-ups on the current topic
    topic_questions = [q for q in session_questions if q.topic_id == last_question.topic_id]
    num_followups_on_current_topic = max(0, len(topic_questions) - 1)

    rule_outcome = last_turn.rule_outcome or RuleOutcomeEnum.incomplete.value
    marks = last_turn.key_point_marks or []

    # Unmet key points (missing, partial, or contradicted)
    unmet = [m for m in marks if m.get("status") in ("missing", "partial", "contradicted")]

    # Check session question limits
    if num_topics_so_far >= session.max_questions and (
        rule_outcome == RuleOutcomeEnum.correct_complete.value or num_followups_on_current_topic >= 2
    ):
        return NextAction(
            action_type="end_session", end_session=True, follow_up_reason="Session max_questions topics completed."
        )

    # Check topic follow-up cap (at most 2 follow-ups per topic)
    if num_followups_on_current_topic >= 2 or rule_outcome == RuleOutcomeEnum.correct_complete.value:
        # Move to a new topic!
        new_unit, new_cat = select_next_topic(
            project_id=session.project_id, session_id=session.id, db=db, focus_categories=session.focus_categories
        )

        # If correct_complete, raise difficulty
        next_diff = (
            raise_difficulty(last_question.difficulty)
            if rule_outcome == RuleOutcomeEnum.correct_complete.value
            else last_question.difficulty
        )

        return NextAction(
            action_type="new_topic",
            target_unit_id=new_unit.id,
            target_category=new_cat,
            target_difficulty=next_diff,
            follow_up_reason="Completed topic or reached 2 follow-ups cap; progressing to new topic.",
            end_session=False,
        )

    # Adaptive follow-ups on current topic (under 2 follow-ups cap):
    target_unit_id = last_question.topic_id

    if rule_outcome == RuleOutcomeEnum.incomplete.value:
        return NextAction(
            action_type="followup_probe",
            target_unit_id=target_unit_id,
            target_category=last_question.category,
            target_difficulty=last_question.difficulty,
            follow_up_reason="Probing missing key points from prior turn.",
            unmet_key_points=unmet,
            end_session=False,
        )

    elif rule_outcome == RuleOutcomeEnum.partially_correct.value:
        # Find a neighboring unit (caller or callee) as a hint
        outgoing = (
            db.query(Edge)
            .filter(Edge.src_unit_id == target_unit_id, Edge.kind == "calls", Edge.dst_unit_id.isnot(None))
            .first()
        )
        incoming = db.query(Edge).filter(Edge.dst_unit_id == target_unit_id, Edge.kind == "calls").first()
        neighbor = outgoing or incoming
        hint_id = (
            neighbor.dst_unit_id
            if (neighbor and neighbor == outgoing)
            else (neighbor.src_unit_id if neighbor else None)
        )

        return NextAction(
            action_type="followup_correction",
            target_unit_id=target_unit_id,
            target_category=last_question.category,
            target_difficulty=last_question.difficulty,
            follow_up_reason="Asking for correction with neighboring unit hint.",
            unmet_key_points=unmet,
            hint_unit_id=hint_id,
            end_session=False,
        )

    elif rule_outcome == RuleOutcomeEnum.conceptual_misunderstanding.value:
        # Lower difficulty for foundational question
        foundational_diff = lower_difficulty(last_question.difficulty)
        return NextAction(
            action_type="followup_foundational",
            target_unit_id=target_unit_id,
            target_category=last_question.category,
            target_difficulty=foundational_diff,
            follow_up_reason="Foundational concept clarification before returning to implementation.",
            unmet_key_points=unmet,
            end_session=False,
        )

    # Default fallback: new topic
    new_unit, new_cat = select_next_topic(session.project_id, session.id, db)
    return NextAction(
        action_type="new_topic",
        target_unit_id=new_unit.id,
        target_category=new_cat,
        target_difficulty=last_question.difficulty,
        end_session=False,
    )


def generate_followup_question(
    session: SessionModel,
    action: NextAction,
    parent_turn: Turn,
    db: Session,
    llm_client: Optional[LLMClient] = None,
    production: bool = True,
) -> Question:
    """Generate follow-up question using action specification."""
    if action.action_type == "new_topic":
        unit = db.query(CodeUnit).filter(CodeUnit.id == action.target_unit_id).first()
        return generate_viva_question(
            project_id=session.project_id,
            session_id=session.id,
            target_unit=unit,
            category=action.target_category,
            difficulty=action.target_difficulty,
            db=db,
            llm_client=llm_client,
            production=production,
        )

    client = llm_client or LLMClient()
    unit = db.query(CodeUnit).filter(CodeUnit.id == action.target_unit_id).first()
    hint_unit = db.query(CodeUnit).filter(CodeUnit.id == action.hint_unit_id).first() if action.hint_unit_id else None

    parent_q = db.query(Question).filter(Question.id == parent_turn.question_id).first()

    prompt_template = (
        FOLLOWUP_PROMPT_PATH.read_text(encoding="utf-8")
        if FOLLOWUP_PROMPT_PATH.exists()
        else ("Generate adaptive follow-up viva question based on unmet key points. Output JSON.")
    )

    prompt = prompt_template.format(
        rule_outcome=parent_turn.rule_outcome,
        unmet_key_points=json.dumps(action.unmet_key_points),
        prior_question=parent_q.text if parent_q else "",
        student_answer=parent_turn.answer_text,
        unit_context=f"{unit.name} ({unit.file_path}:{unit.start_line}-{unit.end_line})",
        neighbor_context=f"{hint_unit.name} in {hint_unit.file_path}" if hint_unit else "None",
    )

    messages = [
        {"role": "system", "content": "You generate adaptive viva follow-up questions. Return valid JSON."},
        {"role": "user", "content": prompt},
    ]

    raw_response = client.call_raw(
        messages=messages,
        purpose="followup_gen",
        prompt_version="v2",
        json_mode=True,
        production=production,
    )
    try:
        data = json.loads(raw_response.get("content", "{}"))
        cand = QuestionCandidate(
            category=action.target_category,
            difficulty=action.target_difficulty,
            question=data.get("question", f"Could you elaborate on {unit.name} regarding the missing aspects?"),
            evidence_unit_ids=[unit.id],
            report_chunk_ids=[],
            key_points=data.get(
                "key_points",
                [
                    {"id": "kp1", "statement": f"Explains {unit.name} details."},
                    {"id": "kp2", "statement": "Clarifies edge cases."},
                    {"id": "kp3", "statement": "Connects to caller/callee components."},
                ],
            ),
            rationale=data.get("rationale", "Follow-up question."),
        )
    except Exception:
        cand = generate_fallback_template_question(unit, action.target_category, action.target_difficulty)

    val = validate_question(cand, session.project_id, session.id, db)
    if not val.valid:
        cand = generate_fallback_template_question(unit, action.target_category, action.target_difficulty)

    new_q = Question(
        id=str(uuid.uuid4()),
        session_id=session.id,
        topic_id=unit.id,
        category=cand.category,
        difficulty=cand.difficulty,
        text=cand.question,
        evidence_unit_ids=cand.evidence_unit_ids,
        report_chunk_ids=cand.report_chunk_ids,
        key_points=cand.key_points,
        prompt_version="v1",
        model=client.model,
    )
    db.add(new_q)
    db.commit()
    db.refresh(new_q)
    return new_q
