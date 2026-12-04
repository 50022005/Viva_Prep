import logging
from datetime import datetime
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.llm.client import LLMClient
from app.models import CodeUnit, Project, Question, SessionModel, Turn

logger = logging.getLogger("vivaprep.viva.report_gen")


def generate_session_report(session_id: str, db: Session, llm_client: LLMClient = None) -> Dict[str, Any]:
    """
    Deterministic aggregation for the session report:
    - Overall score
    - Score per category
    - Score per difficulty
    - List of missed key points with evidence references (path:lines @ sha)
    - 3 to 5 revision topics chosen by lowest scores
    - AI-phrased summary paragraph strictly using deterministic metrics
    """
    session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not session:
        raise ValueError(f"Session {session_id} not found")

    project = db.query(Project).filter(Project.id == session.project_id).first()
    commit_sha = project.commit_sha if project else "head"
    sha_short = commit_sha[:7]

    turns = db.query(Turn).filter(Turn.session_id == session_id).all()
    elapsed_seconds = max(0, int((datetime.utcnow() - session.created_at).total_seconds()))
    time_per_question = []
    for turn in turns:
        question = db.query(Question).filter(Question.id == turn.question_id).first()
        if question:
            time_per_question.append(
                {
                    "question_id": question.id,
                    "question": question.text,
                    "seconds": max(0, int((turn.created_at - question.created_at).total_seconds())),
                }
            )
    if not turns:
        return {
            "session_id": session_id,
            "project_id": session.project_id,
            "overall_score": 0.0,
            "category_scores": {},
            "difficulty_scores": {},
            "missed_key_points": [],
            "revision_topics": [],
            "summary": "No viva turns were recorded for this session.",
            "time_per_question": [],
            "elapsed_seconds": elapsed_seconds,
            "time_limit_seconds": session.time_limit_seconds,
        }

    # 1. Aggregate Scores
    scores = [t.score for t in turns if t.score is not None]
    overall_score = round(sum(scores) / len(scores), 2) if scores else 0.0

    category_buckets: Dict[str, List[float]] = {}
    difficulty_buckets: Dict[str, List[float]] = {}
    unit_scores: Dict[str, List[float]] = {}
    missed_key_points: List[Dict[str, Any]] = []

    for turn in turns:
        q = db.query(Question).filter(Question.id == turn.question_id).first()
        if not q:
            continue

        turn_score = turn.score if turn.score is not None else 0.0
        category_buckets.setdefault(q.category, []).append(turn_score)
        difficulty_buckets.setdefault(q.difficulty, []).append(turn_score)

        if q.topic_id:
            unit_scores.setdefault(q.topic_id, []).append(turn_score)

        # Collect missed or contradicted key points
        marks = turn.key_point_marks or []
        for mark in marks:
            status = mark.get("status")
            if status in ("missing", "contradicted"):
                kp_id = mark.get("id")
                # Find statement
                kp_stmt = ""
                for kp in q.key_points:
                    if kp.get("id") == kp_id:
                        kp_stmt = kp.get("statement", "")
                        break

                evidence_ref = mark.get("evidence_ref")
                if not evidence_ref and q.evidence_unit_ids:
                    first_u = db.query(CodeUnit).filter(CodeUnit.id == q.evidence_unit_ids[0]).first()
                    if first_u:
                        evidence_ref = f"{first_u.file_path}:{first_u.start_line}-{first_u.end_line} @ {sha_short}"

                missed_key_points.append(
                    {
                        "turn_id": turn.id,
                        "question_text": q.text,
                        "key_point_id": kp_id,
                        "statement": kp_stmt,
                        "status": status,
                        "evidence_ref": evidence_ref,
                    }
                )

    category_scores = {cat: round(sum(vals) / len(vals), 2) for cat, vals in category_buckets.items()}
    difficulty_scores = {diff: round(sum(vals) / len(vals), 2) for diff, vals in difficulty_buckets.items()}

    # 2. Select 3 to 5 Revision Topics by lowest scores
    sorted_units = sorted(unit_scores.items(), key=lambda item: sum(item[1]) / len(item[1]))

    revision_topics: List[Dict[str, Any]] = []
    for uid, u_scores in sorted_units[:5]:
        unit = db.query(CodeUnit).filter(CodeUnit.id == uid).first()
        if unit:
            avg_u_score = round(sum(u_scores) / len(u_scores), 2)
            revision_topics.append(
                {
                    "unit_id": unit.id,
                    "name": unit.name,
                    "qualified_name": unit.qualified_name,
                    "file_path": unit.file_path,
                    "reference": f"{unit.file_path}:{unit.start_line}-{unit.end_line} @ {sha_short}",
                    "average_score": avg_u_score,
                    "recommendation": f"Review logic flow, edge cases, and call dependencies in {unit.name}.",
                }
            )

    # If fewer than 3, add other units with lowest performance
    if len(revision_topics) < 3:
        all_units = (
            db.query(CodeUnit)
            .filter(CodeUnit.project_id == session.project_id, CodeUnit.kind.in_(["function", "method"]))
            .all()
        )
        for u in all_units:
            if u.id not in [rt["unit_id"] for rt in revision_topics]:
                revision_topics.append(
                    {
                        "unit_id": u.id,
                        "name": u.name,
                        "qualified_name": u.qualified_name,
                        "file_path": u.file_path,
                        "reference": f"{u.file_path}:{u.start_line}-{u.end_line} @ {sha_short}",
                        "average_score": 0.0,
                        "recommendation": f"Inspect implementation details for {u.name}.",
                    }
                )
                if len(revision_topics) >= 3:
                    break

    # 3. Deterministic summary text
    summary = (
        f"Viva Session Report for {project.name if project else 'Project'} "
        f"completed with an overall score of {int(overall_score * 100)}%. "
        f"Evaluated across {len(turns)} viva turns with {len(category_scores)} distinct categories. "
        f"{len(missed_key_points)} key points require further review. "
        f"Identified {len(revision_topics)} priority revision areas based on implementation understanding."
    )

    return {
        "session_id": session_id,
        "project_id": session.project_id,
        "overall_score": overall_score,
        "category_scores": category_scores,
        "difficulty_scores": difficulty_scores,
        "missed_key_points": missed_key_points,
        "revision_topics": revision_topics,
        "summary": summary,
        "time_per_question": time_per_question,
        "elapsed_seconds": elapsed_seconds,
        "time_limit_seconds": session.time_limit_seconds,
    }
