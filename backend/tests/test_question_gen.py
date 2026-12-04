import json
from pathlib import Path

import pytest

from app.ingest.indexer import run_project_indexing
from app.models import CodeUnit, Project, SessionModel
from app.schemas import CategoryEnum
from app.viva.question_gen import generate_fallback_template_question, generate_viva_question
from app.viva.topic_selector import select_next_topic
from app.viva.validators import QuestionCandidate, has_long_verbatim_span, validate_question

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def qgen_project_and_session():
    from app.db import SessionLocal

    db = SessionLocal()
    try:
        # Check existing or create
        proj = db.query(Project).filter(Project.name == "qgen-test-repo").first()
        if not proj:
            proj = Project(
                name="qgen-test-repo",
                repo_url=str(FIXTURES_DIR / "sample_repo"),
                commit_sha="qgensha1234567890",
                status="pending",
            )
            db.add(proj)
            db.commit()
            db.refresh(proj)
            run_project_indexing(
                project_id=proj.id,
                repo_url=proj.repo_url,
                commit_sha=proj.commit_sha,
                report_file_path=str(FIXTURES_DIR / "sample_report.pdf"),
                db=db,
            )

        sess = SessionModel(
            project_id=proj.id,
            difficulty="intermediate",
            focus_categories=[c.value for c in CategoryEnum],
            max_questions=20,
            status="in_progress",
        )
        db.add(sess)
        db.commit()
        db.refresh(sess)
        return proj.id, sess.id
    finally:
        db.close()


def test_validators_each_rule(qgen_project_and_session, db_session):
    proj_id, sess_id = qgen_project_and_session
    unit = db_session.query(CodeUnit).filter(CodeUnit.project_id == proj_id).first()

    # Rule 1: Invalid category
    cand1 = QuestionCandidate(
        category="invalid_category",
        difficulty="intermediate",
        question="What does this function do?",
        evidence_unit_ids=[unit.id],
        report_chunk_ids=[],
        key_points=[{"id": "1", "statement": "a"}, {"id": "2", "statement": "b"}, {"id": "3", "statement": "c"}],
    )
    res1 = validate_question(cand1, proj_id, sess_id, db_session)
    assert not res1.valid
    assert "Invalid category" in res1.error

    # Rule 2: Invalid difficulty
    cand2 = QuestionCandidate(
        category="code_understanding",
        difficulty="super_hard",
        question="What does this function do?",
        evidence_unit_ids=[unit.id],
        report_chunk_ids=[],
        key_points=[{"id": "1", "statement": "a"}, {"id": "2", "statement": "b"}, {"id": "3", "statement": "c"}],
    )
    res2 = validate_question(cand2, proj_id, sess_id, db_session)
    assert not res2.valid
    assert "Invalid difficulty" in res2.error

    # Rule 3: Key points count (< 3 or > 6)
    cand3 = QuestionCandidate(
        category="code_understanding",
        difficulty="intermediate",
        question="What does this function do?",
        evidence_unit_ids=[unit.id],
        report_chunk_ids=[],
        key_points=[{"id": "1", "statement": "only one point"}],
    )
    res3 = validate_question(cand3, proj_id, sess_id, db_session)
    assert not res3.valid
    assert "Key points count" in res3.error

    # Rule 4: Non-existent evidence unit
    cand4 = QuestionCandidate(
        category="code_understanding",
        difficulty="intermediate",
        question="What does this function do?",
        evidence_unit_ids=["non-existent-uuid-1234"],
        report_chunk_ids=[],
        key_points=[{"id": "1", "statement": "a"}, {"id": "2", "statement": "b"}, {"id": "3", "statement": "c"}],
    )
    res4 = validate_question(cand4, proj_id, sess_id, db_session)
    assert not res4.valid
    assert "does not exist in project" in res4.error

    # Rule 5: Verbatim report quoting
    cand5 = QuestionCandidate(
        category="code_understanding",
        difficulty="intermediate",
        question="VivaPrep is an autonomous viva preparation system designed to evaluate student understanding of code",
        evidence_unit_ids=[unit.id],
        report_chunk_ids=[],
        key_points=[{"id": "1", "statement": "a"}, {"id": "2", "statement": "b"}, {"id": "3", "statement": "c"}],
    )
    res5 = validate_question(cand5, proj_id, sess_id, db_session)
    assert not res5.valid
    assert "verbatim span from report chunk" in res5.error


def test_verbatim_span_detector():
    text_a = "Here is an example containing eight consecutive words matching the original source perfectly."
    text_b = "Source has eight consecutive words matching the original source perfectly in text."
    assert has_long_verbatim_span(text_a, text_b, span_words=8) is True
    assert has_long_verbatim_span("completely different text", text_b, span_words=8) is False


def test_generate_fallback_template(qgen_project_and_session, db_session):
    proj_id, sess_id = qgen_project_and_session
    unit = db_session.query(CodeUnit).filter(CodeUnit.project_id == proj_id, CodeUnit.name == "multiply").first()

    fallback = generate_fallback_template_question(unit, "debugging", "intermediate")
    res = validate_question(fallback, proj_id, sess_id, db_session)
    assert res.valid is True
    assert "multiply" in fallback.question
    assert len(fallback.key_points) == 3


def test_generate_researches_with_tools_then_requests_json(qgen_project_and_session, db_session, monkeypatch):
    proj_id, _ = qgen_project_and_session
    target = db_session.query(CodeUnit).filter(CodeUnit.project_id == proj_id, CodeUnit.name == "multiply").first()
    assert target is not None
    session = SessionModel(
        project_id=proj_id,
        difficulty="intermediate",
        focus_categories=[],
        max_questions=1,
        status="in_progress",
    )
    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)
    requests = []

    class FakeClient:
        model = "test-model"

        def call_raw(self, **kwargs):
            requests.append(kwargs)
            if len(requests) == 1:
                return {
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "type": "function",
                            "function": {"name": "search_code", "arguments": '{"query":"multiply"}'},
                        }
                    ],
                }
            if len(requests) == 2:
                return {"content": "The multiply function accumulates repeated additions.", "tool_calls": []}
            return {
                "content": json.dumps(
                    {
                        "category": "code_understanding",
                        "difficulty": "intermediate",
                        "question": "How does multiply handle repeated additions for negative inputs?",
                        "evidence_unit_ids": [target.id],
                        "report_chunk_ids": [],
                        "key_points": [
                            {"id": "kp1", "statement": "Explains how the multiplier controls repeated addition."},
                            {"id": "kp2", "statement": "Describes how negative inputs affect the result."},
                            {"id": "kp3", "statement": "Identifies the returned accumulated value."},
                        ],
                    }
                ),
                "tool_calls": [],
            }

    monkeypatch.setattr(
        "app.viva.question_gen.execute_tool_call",
        lambda *args: {"results": [{"unit_id": target.id}]},
    )
    question = generate_viva_question(
        project_id=proj_id,
        session_id=session.id,
        target_unit=target,
        category="code_understanding",
        difficulty="intermediate",
        db=db_session,
        llm_client=FakeClient(),
    )

    assert len(requests) == 3
    assert any(tool["function"]["name"] == "search_code" for tool in requests[0]["tools"])
    assert requests[0].get("json_mode") is None
    assert requests[1].get("json_mode") is None
    assert "UNTRUSTED_RESEARCH_NOTES" in requests[2]["messages"][1]["content"]
    assert requests[2]["json_mode"] is True
    assert "tools" not in requests[2]
    assert question.evidence_unit_ids == [target.id]


def test_question_generation_uses_small_model_before_template_fallback(qgen_project_and_session, db_session):
    from app.config import settings

    proj_id, _ = qgen_project_and_session
    target = db_session.query(CodeUnit).filter(CodeUnit.project_id == proj_id, CodeUnit.name == "multiply").first()
    session = SessionModel(project_id=proj_id, difficulty="intermediate", focus_categories=[], max_questions=1)
    db_session.add(session)
    db_session.commit()
    requests = []

    class InvalidClient:
        model = "test-primary"

        def call_raw(self, **kwargs):
            requests.append(kwargs)
            return {"content": "{}", "tool_calls": []}

    question = generate_viva_question(
        project_id=proj_id,
        session_id=session.id,
        target_unit=target,
        category="debugging",
        difficulty="intermediate",
        db=db_session,
        llm_client=InvalidClient(),
        max_retries=1,
    )
    assert question.model == settings.LLM_MODEL_SMALL
    assert requests[-1]["model"] == settings.LLM_MODEL_SMALL
    assert requests[-1]["fallback"] is True
    assert "multiply" in question.text


def test_generate_20_questions_pass_validators(qgen_project_and_session, db_session):
    """
    Gate requirement: 20 generated questions pass validators; rejection and fallback are logged.
    """
    proj_id, sess_id = qgen_project_and_session

    generated_questions = []
    for i in range(20):
        unit, category = select_next_topic(proj_id, sess_id, db_session)
        difficulty = "intermediate"

        q = generate_viva_question(
            project_id=proj_id,
            session_id=sess_id,
            target_unit=unit,
            category=category,
            difficulty=difficulty,
            db=db_session,
        )

        assert q.id is not None
        assert len(q.evidence_unit_ids) > 0
        assert len(q.key_points) >= 3 and len(q.key_points) <= 6

        # Re-validate against strict validator
        cand = QuestionCandidate(
            category=q.category,
            difficulty=q.difficulty,
            question=q.text,
            evidence_unit_ids=q.evidence_unit_ids,
            report_chunk_ids=q.report_chunk_ids,
            key_points=q.key_points,
        )
        val = validate_question(cand, proj_id, None, db_session)
        assert val.valid is True, f"Question {i} failed validation: {val.error}"
        generated_questions.append(q)

    assert len(generated_questions) == 20
    # Ensure category coverage
    categories_present = {q.category for q in generated_questions}
    assert len(categories_present) >= 4, f"Expected good category distribution, got {categories_present}"
