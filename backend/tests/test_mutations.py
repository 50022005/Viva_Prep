import hashlib

import pytest
from fastapi import HTTPException

from app.api.projects import answer_mutation_challenge, create_mutation_challenge
from app.models import CodeUnit, MutationChallenge, Project
from app.schemas import MutationAnswerRequest
from app.viva.mutations import mutate_function


@pytest.mark.parametrize(
    ("source", "expected_kind", "mutated_piece"),
    [
        ("def f(x):\n    return x == 2\n", "comparison_operator", "x != 2"),
        ("def f():\n    return list(range(4))\n", "range_bound", "range(5)"),
        ("def f():\n    return combine('left', 'right')\n", "argument_order", "combine('right', 'left')"),
        ("def f(x):\n    if x is None:\n        raise ValueError()\n    return x\n", "input_guard", "return x"),
    ],
)
def test_mutation_operators_only_change_the_returned_copy(source, expected_kind, mutated_piece):
    original = source
    mutation = mutate_function(source)
    assert mutation is not None
    assert mutation.kind == expected_kind
    assert mutated_piece in mutation.source
    assert source == original


def test_mutation_offsets_handle_unicode_before_the_changed_expression():
    source = "# café\ndef f():\n    return list(range(4))\n"
    mutation = mutate_function(source)
    assert mutation is not None
    assert "range(5)" in mutation.source
    assert "# café" in mutation.source


def test_mutation_challenge_uses_deterministic_key_and_leaves_indexed_source_unchanged(db_session, test_user):
    project = Project(
        name="mutation-repo",
        repo_url="https://github.com/example/mutation-repo",
        commit_sha="b" * 40,
        owner_id=test_user.id,
        status="ready",
    )
    db_session.add(project)
    db_session.commit()
    original = "def check(value):\n    return value == 5\n"
    unit = CodeUnit(
        project_id=project.id,
        file_path="check.py",
        name="check",
        qualified_name="check",
        kind="function",
        start_line=1,
        end_line=2,
        source=original,
    )
    db_session.add(unit)
    db_session.commit()

    challenge_response = create_mutation_challenge(project.id, unit.id, db_session, test_user)
    challenge = db_session.get(MutationChallenge, challenge_response["id"])
    assert challenge_response["mutated_source"] != original
    assert challenge.original_hash == hashlib.sha256(original.encode()).hexdigest()
    assert db_session.get(CodeUnit, unit.id).source == original
    result = answer_mutation_challenge(
        project.id, challenge.id, MutationAnswerRequest(answer="comparison_operator"), db_session, test_user
    )
    assert result["correct"] is True
    with pytest.raises(HTTPException) as exc:
        answer_mutation_challenge(
            project.id, challenge.id, MutationAnswerRequest(answer="comparison_operator"), db_session, test_user
        )
    assert exc.value.status_code == 409
