import uuid
from pathlib import Path

from app.ingest.callgraph import build_call_graph
from app.ingest.parser import parse_python_file

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "sample_repo"


def test_callgraph_resolution():
    math_units = parse_python_file(FIXTURES_DIR / "math_ops.py", FIXTURES_DIR)
    serv_units = parse_python_file(FIXTURES_DIR / "service.py", FIXTURES_DIR)

    all_units = math_units + serv_units
    units_with_ids = [(str(uuid.uuid4()), u) for u in all_units]
    name_to_id = {u.name: uid for uid, u in units_with_ids if u.kind in ("function", "method")}

    edges = build_call_graph(units_with_ids)

    # 1. Verify multiply -> calls -> add
    mul_id = name_to_id["multiply"]
    add_id = name_to_id["add"]

    mul_edges = [e for e in edges if e.src_unit_id == mul_id and e.kind == "calls"]
    mul_dst_ids = [e.dst_unit_id for e in mul_edges]
    assert add_id in mul_dst_ids, "Expected multiply to have resolved call edge to add"

    # 2. Verify compute -> calls -> multiply
    compute_id = name_to_id["compute"]
    comp_edges = [e for e in edges if e.src_unit_id == compute_id and e.kind == "calls"]
    comp_dst_ids = [e.dst_unit_id for e in comp_edges]
    assert mul_id in comp_dst_ids, "Expected compute to have resolved call edge to multiply"

    # 3. Verify imports
    import_edges = [e for e in edges if e.kind == "imports"]
    assert len(import_edges) > 0
