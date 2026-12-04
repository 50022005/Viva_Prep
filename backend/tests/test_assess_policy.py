from pathlib import Path

import pytest

from app.models import CodeUnit, Project, Question, SessionModel, Turn
from app.schemas import RuleOutcomeEnum
from app.viva.assess import assess_student_answer, compute_score_from_marks, derive_rule_outcome, verify_quote
from app.viva.policy import decide_next_step, lower_difficulty, raise_difficulty

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_quote_verification():
    answer = "We used repetitive addition in the multiply loop to compute the result."

    # Valid verbatim substring
    assert verify_quote("repetitive addition in the multiply loop", answer) is True

    # Whitespace variations
    assert verify_quote("repetitive   addition \n in the multiply loop", answer) is True

    # Hallucinated or non-matching quote
    assert verify_quote("we used bitwise shifting operations", answer) is False
    assert verify_quote(None, answer) is False
    assert verify_quote("", answer) is False


def test_invalid_assessment_response_is_marked_for_human_review(db_session):
    question = Question(
        session_id="test-session",
        category="code_understanding",
        difficulty="intermediate",
        text="Explain the function.",
        evidence_unit_ids=[],
        report_chunk_ids=[],
        key_points=[{"id": "kp1", "statement": "Explains the result."}],
        prompt_version="v2",
        model="test",
    )

    class InvalidClient:
        def call_raw(self, **kwargs):
            return {"content": "not valid JSON"}

    result = assess_student_answer(question, "It returns the sum.", db_session, llm_client=InvalidClient())
    assert result.needs_review is True
    assert result.key_point_marks[0]["status"] == "missing"


def test_score_calculation():
    # 3 covered -> 1.0
    marks_all_cov = [{"status": "covered"}, {"status": "covered"}, {"status": "covered"}]
    assert compute_score_from_marks(marks_all_cov) == 1.0

    # 2 covered, 1 missing -> 2/3
    marks_partial_missing = [{"status": "covered"}, {"status": "covered"}, {"status": "missing"}]
    assert compute_score_from_marks(marks_partial_missing) == pytest.approx(0.6667, abs=1e-4)

    # 1 covered (1.0), 1 partial (0.5), 1 contradicted (-0.5) -> 1.0 / 3
    marks_mixed = [{"status": "covered"}, {"status": "partial"}, {"status": "contradicted"}]
    assert compute_score_from_marks(marks_mixed) == pytest.approx(0.3333, abs=1e-4)

    # All contradicted -> floored at 0.0
    marks_contra = [{"status": "contradicted"}, {"status": "contradicted"}]
    assert compute_score_from_marks(marks_contra) == 0.0


def test_rule_outcome_derivation_all_rows():
    # Row 1: All covered -> correct_complete
    m1 = [{"status": "covered"}, {"status": "covered"}]
    assert derive_rule_outcome(m1) == RuleOutcomeEnum.correct_complete.value

    # Row 2: Some missing / partial, none contradicted -> incomplete
    m2 = [{"status": "covered"}, {"status": "missing"}]
    assert derive_rule_outcome(m2) == RuleOutcomeEnum.incomplete.value
    m2_part = [{"status": "partial"}, {"status": "covered"}]
    assert derive_rule_outcome(m2_part) == RuleOutcomeEnum.incomplete.value

    # Row 3: At least one contradicted and at least one covered -> partially_correct
    m3 = [{"status": "covered"}, {"status": "contradicted"}]
    assert derive_rule_outcome(m3) == RuleOutcomeEnum.partially_correct.value

    # Row 4: Contradicted with none covered -> conceptual_misunderstanding
    m4 = [{"status": "contradicted"}, {"status": "missing"}]
    assert derive_rule_outcome(m4) == RuleOutcomeEnum.conceptual_misunderstanding.value

    # Misconception true overrides to conceptual_misunderstanding
    assert derive_rule_outcome(m1, misconception=True) == RuleOutcomeEnum.conceptual_misunderstanding.value


def test_difficulty_stepping():
    assert raise_difficulty("introductory") == "intermediate"
    assert raise_difficulty("intermediate") == "advanced"
    assert raise_difficulty("advanced") == "advanced"  # Capped

    assert lower_difficulty("advanced") == "intermediate"
    assert lower_difficulty("intermediate") == "introductory"
    assert lower_difficulty("introductory") == "introductory"  # Floored


def test_policy_decisions_every_row(db_session):
    # Setup test project and session
    proj = Project(
        name="policy-test-proj",
        repo_url="https://github.com/test/policy-test",
        commit_sha="policysha123",
        status="ready",
    )
    db_session.add(proj)
    db_session.commit()

    u1 = CodeUnit(
        project_id=proj.id,
        file_path="main.py",
        name="fn_one",
        qualified_name="main.fn_one",
        kind="function",
        start_line=1,
        end_line=10,
        source="def fn_one(): pass",
    )
    u2 = CodeUnit(
        project_id=proj.id,
        file_path="main.py",
        name="fn_two",
        qualified_name="main.fn_two",
        kind="function",
        start_line=15,
        end_line=25,
        source="def fn_two(): pass",
    )
    db_session.add_all([u1, u2])
    db_session.commit()

    sess = SessionModel(
        project_id=proj.id,
        difficulty="intermediate",
        focus_categories=["code_understanding"],
        max_questions=6,
        status="in_progress",
    )
    db_session.add(sess)
    db_session.commit()

    q1 = Question(
        session_id=sess.id,
        topic_id=u1.id,
        category="code_understanding",
        difficulty="intermediate",
        text="Explain fn_one",
        evidence_unit_ids=[u1.id],
        key_points=[{"id": "kp1", "statement": "Does thing"}],
        prompt_version="v1",
        model="mock-model",
    )
    db_session.add(q1)
    db_session.commit()

    # 1. Correct Complete: should move to new topic and raise difficulty
    t_correct = Turn(
        session_id=sess.id,
        question_id=q1.id,
        answer_text="Correct answer",
        score=1.0,
        rule_outcome=RuleOutcomeEnum.correct_complete.value,
    )
    db_session.add(t_correct)
    db_session.commit()

    action_correct = decide_next_step(sess, t_correct, db_session)
    assert action_correct.action_type == "new_topic"
    assert action_correct.target_difficulty == "advanced"

    # 2. Incomplete: should trigger followup_probe
    t_inc = Turn(
        session_id=sess.id,
        question_id=q1.id,
        answer_text="Partial answer",
        score=0.5,
        rule_outcome=RuleOutcomeEnum.incomplete.value,
        key_point_marks=[{"id": "kp1", "status": "missing"}],
    )
    db_session.add(t_inc)
    db_session.commit()

    action_inc = decide_next_step(sess, t_inc, db_session)
    assert action_inc.action_type == "followup_probe"

    # 3. Partially Correct: should trigger followup_correction
    t_part = Turn(
        session_id=sess.id,
        question_id=q1.id,
        answer_text="Answer with mistake",
        score=0.25,
        rule_outcome=RuleOutcomeEnum.partially_correct.value,
        key_point_marks=[{"id": "kp1", "status": "contradicted"}],
    )
    db_session.add(t_part)
    db_session.commit()

    action_part = decide_next_step(sess, t_part, db_session)
    assert action_part.action_type == "followup_correction"

    # 4. Conceptual Misunderstanding: should trigger followup_foundational with lower difficulty
    t_mis = Turn(
        session_id=sess.id,
        question_id=q1.id,
        answer_text="Completely confused",
        score=0.0,
        rule_outcome=RuleOutcomeEnum.conceptual_misunderstanding.value,
    )
    db_session.add(t_mis)
    db_session.commit()

    action_mis = decide_next_step(sess, t_mis, db_session)
    assert action_mis.action_type == "followup_foundational"
    assert action_mis.target_difficulty == "introductory"

    # 5. Follow-up cap: after 2 follow-ups on same topic, must move to new topic
    q_fu1 = Question(
        session_id=sess.id,
        topic_id=u1.id,
        category="code_understanding",
        difficulty="intermediate",
        text="FU1",
        evidence_unit_ids=[u1.id],
        key_points=[{"id": "kp1", "statement": "pt1"}],
        prompt_version="v1",
        model="mock-model",
    )
    q_fu2 = Question(
        session_id=sess.id,
        topic_id=u1.id,
        category="code_understanding",
        difficulty="intermediate",
        text="FU2",
        evidence_unit_ids=[u1.id],
        key_points=[{"id": "kp1", "statement": "pt1"}],
        prompt_version="v1",
        model="mock-model",
    )
    db_session.add_all([q_fu1, q_fu2])
    db_session.commit()

    t_capped = Turn(
        session_id=sess.id,
        question_id=q_fu2.id,
        answer_text="Still incomplete after 2 follow-ups",
        score=0.5,
        rule_outcome=RuleOutcomeEnum.incomplete.value,
    )
    db_session.add(t_capped)
    db_session.commit()

    action_capped = decide_next_step(sess, t_capped, db_session)
    assert action_capped.action_type == "new_topic", "Should force new topic after 2 follow-ups"


def test_end_to_end_viva_session_via_api(client, db_session, test_user):
    # Ingest fixture repo first
    from app.ingest.indexer import run_project_indexing

    proj = Project(
        name="e2e-session-repo",
        repo_url=str(FIXTURES_DIR / "sample_repo"),
        commit_sha="e2esha123456",
        status="pending",
        owner_id=test_user.id,
    )
    db_session.add(proj)
    db_session.commit()

    run_project_indexing(
        project_id=proj.id,
        repo_url=proj.repo_url,
        commit_sha=proj.commit_sha,
        report_file_path=str(FIXTURES_DIR / "sample_report.pdf"),
        db=db_session,
    )

    # 1. Create Session (POST /sessions)
    create_res = client.post(
        "/sessions",
        json={
            "project_id": proj.id,
            "difficulty": "intermediate",
            "focus_categories": ["code_understanding"],
            "max_questions": 4,
        },
    )
    assert create_res.status_code == 200
    sess_data = create_res.json()
    sess_id = sess_data["id"]
    assert sess_data["status"] == "in_progress"
    assert sess_data["current_question"] is not None
    q1 = sess_data["current_question"]
    assert q1["id"] is not None
    assert len(q1["key_points"]) >= 3

    # 2. Submit Answer (POST /sessions/{id}/answer)
    ans1_res = client.post(
        f"/sessions/{sess_id}/answer",
        json={"answer_text": "We implement repetitive addition in the multiply loop and sum the items."},
    )
    assert ans1_res.status_code == 200
    turn1_data = ans1_res.json()
    assert turn1_data["score"] >= 0.0
    assert turn1_data["rule_outcome"] in [r.value for r in RuleOutcomeEnum]
    assert "feedback" in turn1_data

    # 3. Submit Second Answer
    ans2_res = client.post(
        f"/sessions/{sess_id}/answer",
        json={"answer_text": "Calculator invokes compute which combines multiply and add with precision."},
    )
    assert ans2_res.status_code == 200

    # 4. Get Session Report (GET /sessions/{id}/report)
    rep_res = client.get(f"/sessions/{sess_id}/report")
    assert rep_res.status_code == 200
    rep_data = rep_res.json()
    assert rep_data["session_id"] == sess_id
    assert "overall_score" in rep_data
    assert "category_scores" in rep_data
    assert len(rep_data["revision_topics"]) >= 3
    assert len(rep_data["summary"]) > 0
