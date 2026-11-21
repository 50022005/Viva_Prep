import logging
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models import CodeUnit, Question
from app.schemas import CategoryEnum

logger = logging.getLogger("vivaprep.viva.topic_selector")

ALL_CATEGORIES = [
    CategoryEnum.code_understanding.value,
    CategoryEnum.debugging.value,
    CategoryEnum.design_justification.value,
    CategoryEnum.technical_alternatives.value,
    CategoryEnum.implementation_decisions.value,
    CategoryEnum.evaluation_methodology.value,
]


def score_unit_importance(unit: CodeUnit) -> float:
    """
    Deterministic scoring based on:
    - size (lines of code)
    - number of callers and callees
    - presence of branching logic
    """
    lines = max(1, unit.end_line - unit.start_line + 1)
    callers = len(unit.incoming_edges) if hasattr(unit, "incoming_edges") else 0
    callees = len(unit.outgoing_edges) if hasattr(unit, "outgoing_edges") else 0

    has_branching = any(
        kw in unit.source for kw in ("if ", "for ", "while ", "try:", "except:", "match ")
    )

    score = (lines / 40.0) + (callers * 2.5) + (callees * 1.5) + (3.0 if has_branching else 0.0)
    return float(score)


def select_next_topic(
    project_id: str,
    session_id: Optional[str],
    db: Session,
    focus_categories: Optional[List[str]] = None
) -> Tuple[CodeUnit, str]:
    """
    Selects the next target code unit and category deterministically,
    ensuring diversity and session category coverage.
    """
    # Find units already quizzed in this session
    used_unit_ids = set()
    used_categories = []
    if session_id:
        existing_q = db.query(Question).filter(Question.session_id == session_id).all()
        for q in existing_q:
            if q.topic_id:
                used_unit_ids.add(q.topic_id)
            used_categories.append(q.category)

    # Eligible units: functions and methods (classes as fallback)
    candidates: List[CodeUnit] = db.query(CodeUnit).filter(
        CodeUnit.project_id == project_id,
        CodeUnit.kind.in_(["function", "method", "class"])
    ).all()

    if not candidates:
        # Fallback to any unit in the project
        candidates = db.query(CodeUnit).filter(CodeUnit.project_id == project_id).all()

    if not candidates:
        raise ValueError(f"No code units found for project {project_id}")

    # Prioritize unused units
    available = [c for c in candidates if c.id not in used_unit_ids]
    if not available:
        available = candidates  # recycle if all used

    # Sort deterministically by importance score
    available.sort(key=lambda u: (score_unit_importance(u), u.name), reverse=True)
    selected_unit = available[0]

    # Select category ensuring category rotation / coverage
    categories_pool = focus_categories if focus_categories else ALL_CATEGORIES
    unused_pool = [c for c in categories_pool if c not in used_categories]
    if unused_pool:
        selected_category = unused_pool[0]
    else:
        # Round-robin selection
        selected_category = categories_pool[len(used_categories) % len(categories_pool)]

    logger.info(
        f"Selected topic unit '{selected_unit.qualified_name}' (kind: {selected_unit.kind}, "
        f"score: {score_unit_importance(selected_unit):.2f}) for category '{selected_category}'"
    )
    return selected_unit, selected_category
