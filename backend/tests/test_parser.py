from pathlib import Path

from app.ingest.parser import parse_python_file

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "sample_repo"


def test_parser_math_ops():
    math_file = FIXTURES_DIR / "math_ops.py"
    units = parse_python_file(math_file, FIXTURES_DIR)

    names = {u.name: u for u in units}
    assert "math_ops" in names
    assert names["math_ops"].kind == "module"
    assert "Mathematical operations module." in (names["math_ops"].docstring or "")

    # add function
    assert "add" in names
    add_unit = names["add"]
    assert add_unit.kind == "function"
    assert add_unit.start_line == 4
    assert "Add two numbers together." in add_unit.docstring
    assert "def add(a: int, b: int) -> int:" in add_unit.signature

    # multiply function
    assert "multiply" in names
    mul_unit = names["multiply"]
    assert mul_unit.kind == "function"
    assert mul_unit.has_branching is True
    assert "add" in mul_unit.calls

    # Calculator class
    assert "Calculator" in names
    calc_unit = names["Calculator"]
    assert calc_unit.kind == "class"

    # compute method
    assert "compute" in names
    comp_unit = names["compute"]
    assert comp_unit.kind == "method"
    assert comp_unit.qualified_name == "math_ops.Calculator.compute"
    assert "multiply" in comp_unit.calls
    assert "add" in comp_unit.calls


def test_parser_service():
    service_file = FIXTURES_DIR / "service.py"
    units = parse_python_file(service_file, FIXTURES_DIR)
    names = {u.name: u for u in units}

    assert "run_pipeline" in names
    pipe_unit = names["run_pipeline"]
    assert pipe_unit.kind == "function"
    assert pipe_unit.has_branching is True
