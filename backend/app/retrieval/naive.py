import logging
from typing import Dict, List, Tuple

from sqlalchemy.orm import Session

from app.models import CodeUnit, Project
from app.retrieval.base import Evidence, cosine_similarity
from app.retrieval.embed import get_embedding_service

logger = logging.getLogger("vivaprep.retrieval.naive")


def _chunk_file_content(content: str, chunk_size: int = 1400, overlap: int = 200) -> List[Tuple[int, int, str]]:
    """Split raw source file into fixed-size character chunks (approx 400 tokens) with line numbers."""
    lines = content.splitlines(keepends=True)
    if not lines:
        return []

    chunks: List[Tuple[int, int, str]] = []
    current_lines: List[str] = []
    current_len = 0
    start_line = 1

    for line_idx, line in enumerate(lines, start=1):
        current_lines.append(line)
        current_len += len(line)

        if current_len >= chunk_size:
            end_line = line_idx
            chunk_text = "".join(current_lines)
            chunks.append((start_line, end_line, chunk_text))

            # Overlap: keep last few lines
            overlap_lines: List[str] = []
            overlap_len = 0
            for prev_line in reversed(current_lines):
                if overlap_len + len(prev_line) <= overlap:
                    overlap_lines.insert(0, prev_line)
                    overlap_len += len(prev_line)
                else:
                    break

            start_line = end_line - len(overlap_lines) + 1
            current_lines = overlap_lines
            current_len = overlap_len

    if current_lines:
        end_line = len(lines)
        chunks.append((start_line, end_line, "".join(current_lines)))

    return chunks


def retrieve_naive(
    project_id: str,
    query: str,
    k: int = 5,
    db: Session = None
) -> List[Evidence]:
    """
    Naive baseline retrieval:
    Fixed-size text chunks (~400 tokens) of raw files with dense embeddings only.
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        return []

    # Get module units (representing raw files)
    modules = db.query(CodeUnit).filter(
        CodeUnit.project_id == project_id,
        CodeUnit.kind == "module"
    ).all()

    # Get non-module units for linking evidence back to actual code units
    all_units = db.query(CodeUnit).filter(CodeUnit.project_id == project_id).all()
    units_by_file: Dict[str, List[CodeUnit]] = {}
    for u in all_units:
        units_by_file.setdefault(u.file_path, []).append(u)

    embedder = get_embedding_service()
    query_vec = embedder.embed_query(query)

    scored_chunks: List[Tuple[float, str, int, int, str]] = []

    for mod in modules:
        chunks = _chunk_file_content(mod.source)
        if not chunks:
            continue
        chunk_texts = [c[2] for c in chunks]
        chunk_vecs = embedder.embed_texts(chunk_texts)

        for (start_l, end_l, text), vec in zip(chunks, chunk_vecs, strict=False):
            sim = cosine_similarity(query_vec, vec)
            scored_chunks.append((sim, mod.file_path, start_l, end_l, text))

    scored_chunks.sort(key=lambda x: x[0], reverse=True)
    top_chunks = scored_chunks[:k]

    results: List[Evidence] = []
    for score, file_path, start_l, end_l, text in top_chunks:
        # Find closest matching code unit in this line range
        file_candidates = units_by_file.get(file_path, [])
        best_unit = None
        for cand in file_candidates:
            if cand.kind in ("function", "method", "class"):
                if not (end_l < cand.start_line or start_l > cand.end_line):
                    best_unit = cand
                    break

        if best_unit is None and file_candidates:
            best_unit = file_candidates[0]

        unit_id = best_unit.id if best_unit else f"naive-{file_path}-{start_l}"
        name = best_unit.name if best_unit else "chunk"
        qual_name = best_unit.qualified_name if best_unit else file_path
        kind = best_unit.kind if best_unit else "naive_chunk"

        results.append(
            Evidence(
                unit_id=unit_id,
                file_path=file_path,
                name=name,
                qualified_name=qual_name,
                kind=kind,
                start_line=start_l,
                end_line=end_l,
                source=text,
                score=round(score, 4),
                strategy="naive",
                commit_sha=project.commit_sha
            )
        )

    return results
