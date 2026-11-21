import logging
from typing import List, Tuple

from rank_bm25 import BM25Okapi
from sqlalchemy.orm import Session

from app.models import CodeUnit, Project
from app.retrieval.base import Evidence, tokenize_code

logger = logging.getLogger("vivaprep.retrieval.bm25")


def retrieve_bm25(
    project_id: str,
    query: str,
    k: int = 5,
    db: Session = None
) -> List[Evidence]:
    """
    Syntax-aware BM25 keyword search over project code units.
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        return []

    # Retrieve all code units (prioritizing functions, methods, classes)
    units: List[CodeUnit] = db.query(CodeUnit).filter(
        CodeUnit.project_id == project_id
    ).all()

    if not units:
        return []

    # Build corpus
    corpus = []
    for u in units:
        doc_text = f"{u.name} {u.qualified_name} {u.docstring or ''} {u.source}"
        tokens = tokenize_code(doc_text)
        corpus.append(tokens)

    bm25 = BM25Okapi(corpus)
    query_tokens = tokenize_code(query)
    scores = bm25.get_scores(query_tokens)

    scored_units: List[Tuple[float, CodeUnit]] = sorted(
        zip(scores, units, strict=False),
        key=lambda x: x[0],
        reverse=True
    )

    top_units = scored_units[:k]
    results: List[Evidence] = []
    for score, u in top_units:
        results.append(
            Evidence(
                unit_id=u.id,
                file_path=u.file_path,
                name=u.name,
                qualified_name=u.qualified_name,
                kind=u.kind,
                start_line=u.start_line,
                end_line=u.end_line,
                source=u.source,
                score=round(float(score), 4),
                strategy="bm25",
                commit_sha=project.commit_sha
            )
        )

    return results
