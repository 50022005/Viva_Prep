"""Run the manifest-backed functional acceptance cases and write a machine-readable result."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
CASES_FILE = ROOT / "tests" / "functional" / "cases.yaml"
RESULTS_FILE = ROOT / "eval" / "results" / "functional.json"
TEST_TIMEOUT_SECONDS = 600

if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.llm.registry import registry_snapshot


def load_cases(path: Path = CASES_FILE) -> list[dict[str, Any]]:
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict) or document.get("schema_version") != 1:
        raise ValueError(f"{path}: expected a mapping with schema_version: 1")
    cases = document.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError(f"{path}: cases must be a non-empty list")

    seen_ids: set[str] = set()
    validated: list[dict[str, Any]] = []
    for index, case in enumerate(cases, start=1):
        prefix = f"{path}: case {index}"
        if not isinstance(case, dict):
            raise TypeError(f"{prefix} must be a mapping")
        for field in ("id", "title", "criterion_ref", "expected_result"):
            if not isinstance(case.get(field), str) or not case[field].strip():
                raise ValueError(f"{prefix} requires a non-empty {field}")
        case_id = case["id"]
        if case_id in seen_ids:
            raise ValueError(f"{prefix} duplicates id {case_id!r}")
        seen_ids.add(case_id)

        steps = case.get("steps")
        if (
            not isinstance(steps, list)
            or not steps
            or not all(isinstance(step, str) and step.strip() for step in steps)
        ):
            raise ValueError(f"{prefix} requires non-empty string steps")

        test_nodeids = case.get("test_nodeids")
        if (
            not isinstance(test_nodeids, list)
            or not test_nodeids
            or not all(
                isinstance(nodeid, str) and nodeid.strip() for nodeid in test_nodeids
            )
        ):
            raise ValueError(f"{prefix} requires at least one test_nodeids entry")
        for nodeid in test_nodeids:
            test_path, separator, test_name = nodeid.partition("::")
            relative_path = Path(test_path)
            if (
                not separator
                or not test_name.startswith("test_")
                or relative_path.is_absolute()
                or ".." in relative_path.parts
                or not test_path.startswith("backend/tests/")
                or relative_path.suffix != ".py"
                or not (ROOT / relative_path).is_file()
            ):
                raise ValueError(f"{prefix} has invalid pytest node id {nodeid!r}")

        validated.append(case)
    return validated


def run_metadata() -> dict[str, Any]:
    try:
        commit_sha = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        commit_sha = "NOT AVAILABLE"
    registry = registry_snapshot()
    return {
        "commit_sha": commit_sha,
        "model_names": sorted(
            {entry["model"] for entry in registry.values() if entry.get("model")}
        ),
        "prompt_versions": {
            purpose: entry["prompt_version"] for purpose, entry in registry.items()
        },
    }


def _nodeid_from_junit(classname: str, name: str) -> str:
    module_path = Path(*classname.split(".")).with_suffix(".py")
    for candidate in (ROOT / module_path, ROOT / "backend" / module_path):
        if candidate.is_file():
            return f"{candidate.relative_to(ROOT).as_posix()}::{name}"
    return f"{classname}::{name}"


def parse_junit(path: Path) -> dict[str, dict[str, str]]:
    root = ET.parse(path).getroot()
    results: dict[str, dict[str, str]] = {}
    for testcase in root.iter("testcase"):
        classname = testcase.attrib.get("classname", "")
        name = testcase.attrib.get("name", "")
        nodeid = _nodeid_from_junit(classname, name)
        issue = next(
            (
                child
                for child in testcase
                if child.tag in {"failure", "error", "skipped"}
            ),
            None,
        )
        results[nodeid] = {
            "status": "pass" if issue is None else "fail",
            "detail": ""
            if issue is None
            else (issue.attrib.get("message") or (issue.text or "").strip())[:2000],
        }
    return results


def execute(cases: list[dict[str, Any]]) -> dict[str, Any]:
    selected_nodeids = list(
        dict.fromkeys(nodeid for case in cases for nodeid in case["test_nodeids"])
    )
    with tempfile.TemporaryDirectory(prefix="vivaprep-functional-") as temporary_dir:
        junit_path = Path(temporary_dir) / "junit.xml"
        command = [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            f"--junitxml={junit_path}",
            *selected_nodeids,
        ]
        runner_error = ""
        try:
            completed = subprocess.run(
                command,
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=TEST_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired:
            completed = None
            runner_error = f"pytest exceeded {TEST_TIMEOUT_SECONDS} seconds"
        except OSError as exc:
            completed = None
            runner_error = f"could not start pytest: {exc}"

        test_results = parse_junit(junit_path) if junit_path.is_file() else {}
        if completed is not None and completed.returncode != 0 and not test_results:
            runner_error = (
                completed.stderr
                or completed.stdout
                or "pytest failed before producing JUnit results"
            )[-4000:]

    case_results = []
    for case in cases:
        mapped_tests = []
        for nodeid in case["test_nodeids"]:
            result = test_results.get(nodeid)
            if result is None:
                result = {
                    "status": "fail",
                    "detail": runner_error or "pytest did not report this test",
                }
            mapped_tests.append({"nodeid": nodeid, **result})
        passed = all(result["status"] == "pass" for result in mapped_tests)
        case_results.append(
            {
                "id": case["id"],
                "title": case["title"],
                "criterion_ref": case["criterion_ref"],
                "steps": case["steps"],
                "expected_result": case["expected_result"],
                "status": "pass" if passed else "fail",
                "tests": mapped_tests,
            }
        )

    passed_count = sum(case["status"] == "pass" for case in case_results)
    case_count = len(case_results)
    result: dict[str, Any] = {
        "status": "passed" if passed_count == case_count else "failed",
        "case_count": case_count,
        "passed_case_count": passed_count,
        "failed_case_count": case_count - passed_count,
        "pass_rate": passed_count / case_count,
        "cases": case_results,
        "run_metadata": run_metadata(),
    }
    if runner_error:
        result["runner_error"] = runner_error
    return result


def main() -> int:
    cases = load_cases()
    result = execute(cases)
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = RESULTS_FILE.with_suffix(".json.tmp")
    temporary_path.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    temporary_path.replace(RESULTS_FILE)

    print(
        f"Functional cases: {result['passed_case_count']}/{result['case_count']} passed "
        f"({result['pass_rate']:.1%}); results: {RESULTS_FILE.relative_to(ROOT)}"
    )
    if result.get("runner_error"):
        print(result["runner_error"], file=sys.stderr)
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
