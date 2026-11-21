from app.models import CodeUnit, Edge, LLMCall, Project, Question, ReportChunk, SessionModel, Turn


def test_models_crud(db_session):
    # 1. Project
    proj = Project(
        name="test-repo",
        repo_url="https://github.com/example/test-repo",
        commit_sha="a1b2c3d4e5f6",
        status="ready",
    )
    db_session.add(proj)
    db_session.commit()
    assert proj.id is not None

    # 2. CodeUnit
    unit = CodeUnit(
        project_id=proj.id,
        file_path="src/main.py",
        name="calculate",
        qualified_name="src.main.calculate",
        kind="function",
        start_line=10,
        end_line=25,
        source="def calculate(x, y):\n    return x + y\n",
        docstring="Compute sum",
        embedding=[0.01] * 384,
    )
    db_session.add(unit)
    db_session.commit()
    assert unit.id is not None
    assert len(unit.embedding) == 384

    # 3. Edge
    edge = Edge(
        project_id=proj.id, src_unit_id=unit.id, dst_unit_id=None, dst_name="sum", kind="calls"
    )
    db_session.add(edge)
    db_session.commit()
    assert edge.id is not None

    # 4. ReportChunk
    chunk = ReportChunk(
        project_id=proj.id,
        section="Architecture Overview",
        page=2,
        text="The system comprises an ingestion pipeline and retrieval engine.",
        embedding=[0.05] * 384,
    )
    db_session.add(chunk)
    db_session.commit()
    assert chunk.id is not None

    # 5. Session
    sess = SessionModel(
        project_id=proj.id,
        difficulty="intermediate",
        focus_categories=["code_understanding"],
        max_questions=6,
        status="in_progress",
    )
    db_session.add(sess)
    db_session.commit()
    assert sess.id is not None

    # 6. Question
    q = Question(
        session_id=sess.id,
        topic_id=unit.id,
        category="code_understanding",
        difficulty="intermediate",
        text="Explain how calculate handles inputs.",
        evidence_unit_ids=[unit.id],
        report_chunk_ids=[chunk.id],
        key_points=[{"id": "kp1", "statement": "Performs addition"}],
        prompt_version="v1",
        model="llama-3.3-70b-versatile",
    )
    db_session.add(q)
    db_session.commit()
    assert q.id is not None

    # 7. Turn
    t = Turn(
        session_id=sess.id,
        question_id=q.id,
        answer_text="calculate adds x and y and returns sum.",
        score=1.0,
        model_outcome="correct_complete",
        rule_outcome="correct_complete",
    )
    db_session.add(t)
    db_session.commit()
    assert t.id is not None

    # 8. LLMCall
    call = LLMCall(
        purpose="question_gen",
        provider="groq",
        model="llama-3.3-70b-versatile",
        prompt_version="v1",
        input_tokens=1000,
        output_tokens=200,
        latency_ms=350.5,
        cost_usd=0.000748,
    )
    db_session.add(call)
    db_session.commit()
    assert call.id is not None
