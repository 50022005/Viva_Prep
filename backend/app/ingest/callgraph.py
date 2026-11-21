import logging
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from app.ingest.parser import ParsedUnit

logger = logging.getLogger("vivaprep.ingest.callgraph")


@dataclass
class EdgeData:
    src_unit_id: str
    dst_unit_id: Optional[str]
    dst_name: str
    kind: str  # calls | imports


def build_call_graph(
    units_with_ids: List[Tuple[str, ParsedUnit]]
) -> List[EdgeData]:
    """
    Builds call and import edges between code units using import maps and name matching.
    Resolves destination units locally when possible; keeps unresolved names in dst_name.
    
    Limitation Note:
    Dynamic dispatches, monkey-patching, and runtime reflection cannot be statically resolved.
    """
    edges: List[EdgeData] = []

    # Lookup indices
    by_id: Dict[str, ParsedUnit] = {}
    by_qual: Dict[str, str] = {}  # qualified_name -> unit_id
    by_name: Dict[str, List[Tuple[str, ParsedUnit]]] = {}  # short name -> [(id, unit)]
    by_file: Dict[str, List[Tuple[str, ParsedUnit]]] = {}  # file_path -> [(id, unit)]

    for uid, unit in units_with_ids:
        by_id[uid] = unit
        by_qual[unit.qualified_name] = uid
        by_name.setdefault(unit.name, []).append((uid, unit))
        by_file.setdefault(unit.file_path, []).append((uid, unit))

    for src_id, src_unit in units_with_ids:
        # 1. Import edges (only recorded for module units to avoid duplicate noise)
        if src_unit.kind == "module":
            for imp in src_unit.imports:
                dst_id = by_qual.get(imp)
                if not dst_id:
                    # Check if imported short name exists
                    matches = by_name.get(imp.split(".")[-1], [])
                    if len(matches) == 1:
                        dst_id = matches[0][0]
                edges.append(
                    EdgeData(
                        src_unit_id=src_id,
                        dst_unit_id=dst_id,
                        dst_name=imp,
                        kind="imports"
                    )
                )

        # 2. Call edges
        for raw_call in src_unit.calls:
            # Normalize call target (e.g., self.foo -> foo)
            clean_name = raw_call.split(".")[-1]
            resolved_dst_id: Optional[str] = None

            # Check 1: Same class / file local match
            local_units = by_file.get(src_unit.file_path, [])
            for cand_id, cand_unit in local_units:
                if cand_id != src_id and cand_unit.name == clean_name and cand_unit.kind in ("function", "method"):
                    resolved_dst_id = cand_id
                    break

            # Check 2: Qualified name match
            if not resolved_dst_id:
                if raw_call in by_qual:
                    resolved_dst_id = by_qual[raw_call]

            # Check 3: Unique repository-wide name match
            if not resolved_dst_id:
                cands = by_name.get(clean_name, [])
                fn_cands = [c for c in cands if c[1].kind in ("function", "method")]
                if len(fn_cands) == 1:
                    resolved_dst_id = fn_cands[0][0]

            edges.append(
                EdgeData(
                    src_unit_id=src_id,
                    dst_unit_id=resolved_dst_id,
                    dst_name=raw_call,
                    kind="calls"
                )
            )

    logger.info(f"Built {len(edges)} graph edges for {len(units_with_ids)} code units.")
    return edges
