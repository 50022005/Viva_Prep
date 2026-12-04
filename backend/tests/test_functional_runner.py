import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.scripts.run_functional import CASES_FILE, load_cases, parse_junit  # noqa: E402


def test_functional_manifest_references_existing_pytest_cases():
    cases = load_cases()

    assert len(cases) >= 10
    assert all(case["test_nodeids"] for case in cases)


def test_functional_manifest_rejects_duplicate_case_ids(tmp_path):
    cases_file = tmp_path / "cases.yaml"
    cases_file.write_text(
        """
schema_version: 1
cases:
  - id: duplicate
    title: First
    criterion_ref: Phase 1
    steps: [Run]
    expected_result: Pass
    test_nodeids: [backend/tests/test_health.py::test_health_endpoint]
  - id: duplicate
    title: Second
    criterion_ref: Phase 1
    steps: [Run]
    expected_result: Pass
    test_nodeids: [backend/tests/test_health.py::test_health_endpoint]
""",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="duplicates id"):
        load_cases(cases_file)


def test_junit_results_map_to_manifest_node_ids(tmp_path):
    junit_file = tmp_path / "junit.xml"
    junit_file.write_text(
        """<testsuites><testsuite><testcase classname="tests.test_health" name="test_health_endpoint" /></testsuite></testsuites>""",
        encoding="utf-8",
    )

    assert parse_junit(junit_file) == {
        "backend/tests/test_health.py::test_health_endpoint": {"status": "pass", "detail": ""}
    }


def test_case_manifest_path_is_repository_scoped():
    assert CASES_FILE.is_relative_to(ROOT / "tests" / "functional")
