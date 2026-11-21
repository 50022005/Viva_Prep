import json
import logging
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.llm.client import LLMClient
from app.models import CodeUnit, Edge, Question, ReportChunk
from app.retrieval import retrieve
from app.viva.validators import QuestionCandidate, validate_question

logger = logging.getLogger("vivaprep.viva.question_gen")

PROMPT_FILE = Path(__file__).parent.parent / "llm" / "prompts" / "question_gen.v1.md"


def get_question_gen_system_prompt() -> str:
    if PROMPT_FILE.exists():
        return PROMPT_FILE.read_text(encoding="utf-8")
    return (
        "You are an expert viva examiner. Generate technically rigorous questions testing "
        "student code implementation understanding. Output valid JSON."
    )


def execute_tool_call(
    tool_name: str,
    args: Dict[str, Any],
    project_id: str,
    db: Session
) -> Dict[str, Any]:
    """Execute read-only tools capped per question generation."""
    try:
        if tool_name == "search_code":
            query = args.get("query", "")
            evidence_list = retrieve(project_id, query, k=3, strategy="hybrid", db=db)
            return {
                "results": [
                    {
                        "unit_id": e.unit_id,
                        "name": e.name,
                        "file_path": e.file_path,
                        "lines": f"{e.start_line}-{e.end_line}",
                        "signature": e.source.splitlines()[0] if e.source else ""
                    }
                    for e in evidence_list
                ]
            }

        elif tool_name == "get_unit":
            unit_id = args.get("id")
            unit = db.query(CodeUnit).filter(CodeUnit.id == unit_id, CodeUnit.project_id == project_id).first()
            if not unit:
                return {"error": f"Unit {unit_id} not found"}
            return {
                "unit_id": unit.id,
                "name": unit.name,
                "qualified_name": unit.qualified_name,
                "kind": unit.kind,
                "file_path": unit.file_path,
                "start_line": unit.start_line,
                "end_line": unit.end_line,
                "docstring": unit.docstring,
                "source": unit.source[:1500]  # capped
            }

        elif tool_name == "get_callers":
            unit_id = args.get("id")
            edges = db.query(Edge).filter(
                Edge.project_id == project_id,
                Edge.dst_unit_id == unit_id,
                Edge.kind == "calls"
            ).all()
            caller_units = [db.query(CodeUnit).filter(CodeUnit.id == e.src_unit_id).first() for e in edges]
            return {
                "callers": [
                    {"unit_id": u.id, "name": u.name, "file_path": u.file_path}
                    for u in caller_units if u
                ]
            }

        elif tool_name == "get_callees":
            unit_id = args.get("id")
            edges = db.query(Edge).filter(
                Edge.project_id == project_id,
                Edge.src_unit_id == unit_id,
                Edge.kind == "calls"
            ).all()
            return {
                "callees": [
                    {"dst_unit_id": e.dst_unit_id, "dst_name": e.dst_name}
                    for e in edges
                ]
            }

        elif tool_name == "read_report_section":
            section_query = args.get("section", "").lower()
            chunks = db.query(ReportChunk).filter(ReportChunk.project_id == project_id).all()
            matches = [c for c in chunks if section_query in c.section.lower()][:2]
            return {
                "sections": [{"section": c.section, "page": c.page, "text": c.text[:600]} for c in matches]
            }

        return {"error": f"Unknown tool: {tool_name}"}
    except Exception as e:
        logger.warning(f"Tool execution failed for {tool_name}: {e}")
        return {"error": str(e)}


def generate_fallback_template_question(
    unit: CodeUnit,
    category: str,
    difficulty: str
) -> QuestionCandidate:
    """
    Deterministic fallback question generated when LLM output repeatedly fails validation.
    Guarantees that a valid, evidence-grounded question is always produced.
    """
    first_line = unit.source.splitlines()[0] if unit.source else unit.name
    question_text = (
        f"In `{unit.file_path}` (lines {unit.start_line}-{unit.end_line}), how does the `{unit.name}` "
        f"{unit.kind} handle its input parameters, logic execution, and potential edge cases?"
    )
    key_points = [
        {"id": "kp1", "statement": f"Identifies the role and responsibilities of `{unit.name}` in `{unit.file_path}`."},
        {"id": "kp2", "statement": f"Explains the execution flow and branching within `{first_line}`."},
        {"id": "kp3", "statement": "Addresses input validation, edge cases, and return value handling."}
    ]
    return QuestionCandidate(
        category=category,
        difficulty=difficulty,
        question=question_text,
        evidence_unit_ids=[unit.id],
        report_chunk_ids=[],
        key_points=key_points,
        rationale="Deterministic fallback template grounded on verified unit code."
    )


def generate_viva_question(
    project_id: str,
    session_id: str,
    target_unit: CodeUnit,
    category: str,
    difficulty: str,
    db: Session,
    llm_client: Optional[LLMClient] = None,
    max_tool_calls: int = 6,
    max_retries: int = 2
) -> Question:
    """
    Generates an evidence-grounded viva question using an LLM agent with tools,
    enforcing deterministic validators and graceful template fallback.
    """
    client = llm_client or LLMClient()
    system_prompt = get_question_gen_system_prompt()

    user_prompt = (
        f"Generate a viva question for project {project_id}.\n"
        f"Target Unit: {target_unit.name} ({target_unit.kind}) in {target_unit.file_path}:{target_unit.start_line}-{target_unit.end_line}\n"
        f"Unit ID: {target_unit.id}\n"
        f"Category: {category}\n"
        f"Difficulty: {difficulty}\n\n"
        f"Unit Source Snippet:\n```python\n{target_unit.source[:1200]}\n```\n\n"
        "Explore relationships using tools if needed, then output your final question in valid JSON matching schema."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    candidate: Optional[QuestionCandidate] = None

    for attempt in range(max_retries + 1):
        try:
            raw_response = client.call_raw(
                messages=messages,
                purpose="question_gen",
                prompt_version="v1",
                json_mode=True
            )
            content = raw_response.get("content", "{}")
            data = json.loads(content)

            candidate = QuestionCandidate(
                category=data.get("category", category),
                difficulty=data.get("difficulty", difficulty),
                question=data.get("question", ""),
                evidence_unit_ids=data.get("evidence_unit_ids", [target_unit.id]),
                report_chunk_ids=data.get("report_chunk_ids", []),
                key_points=data.get("key_points", []),
                rationale=data.get("rationale", "")
            )

            # Ensure evidence includes target unit
            if target_unit.id not in candidate.evidence_unit_ids:
                candidate.evidence_unit_ids.append(target_unit.id)

            # Validate candidate
            val_res = validate_question(
                candidate=candidate,
                project_id=project_id,
                session_id=session_id,
                db=db
            )

            if val_res.valid:
                logger.info(f"Question generation passed validators on attempt {attempt + 1}")
                break
            else:
                logger.warning(
                    f"Question candidate rejected on attempt {attempt + 1}: {val_res.error}. "
                    f"Candidate text: '{candidate.question[:60]}...'"
                )
                if attempt < max_retries:
                    messages.append({"role": "assistant", "content": content})
                    messages.append({
                        "role": "user",
                        "content": f"Your question was rejected by our strict validator: {val_res.error}. "
                                   f"Please correct the issue and output valid JSON adhering strictly to the schema."
                    })

        except Exception as e:
            logger.warning(f"Error during question generation attempt {attempt + 1}: {e}")

    # Fallback if invalid after max retries
    if candidate is None or not val_res.valid:
        logger.warning(
            f"Question generation failed after {max_retries} attempts; falling back to deterministic template question."
        )
        candidate = generate_fallback_template_question(target_unit, category, difficulty)

    # Persist question to DB
    db_question = Question(
        id=str(uuid.uuid4()),
        session_id=session_id,
        topic_id=target_unit.id,
        category=candidate.category,
        difficulty=candidate.difficulty,
        text=candidate.question,
        evidence_unit_ids=candidate.evidence_unit_ids,
        report_chunk_ids=candidate.report_chunk_ids,
        key_points=candidate.key_points,
        prompt_version="v1",
        model=client.model
    )
    db.add(db_question)
    db.commit()
    db.refresh(db_question)

    return db_question
