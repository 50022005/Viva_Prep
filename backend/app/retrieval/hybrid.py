import logging
from typing import Dict, List, Set, Tuple

from rank_bm25 import BM25Okapi
from sqlalchemy.orm import Session

from app.models import CodeUnit, Edge, Project
from app.retrieval.base import Evidence, cosine_similarity, tokenize_code
from app.retrieval.embed import get_embedding_service

logger = logging.getLogger("vivaprep.retrieval.hybrid")


def retrieve_hybrid(
    project_id: str,
    query: str,
    k: int = 5,
    db: Session = None
) -> List[Evidence]:
    """
    Syntax-aware hybrid retrieval combining BM25 keyword search and dense embedding
    similarity via Reciprocal Rank Fusion (RRF).
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        return []

    units: List[CodeUnit] = db.query(CodeUnit).filter(
        CodeUnit.project_id == project_id
    ).all()

    if not units:
        return []

    # 1. BM25 Ranking
    corpus = [
        tokenize_code(f"{u.name} {u.qualified_name} {u.docstring or ''} {u.source}")
        for u in units
    ]
    bm25 = BM25Okapi(corpus)
    query_tokens = tokenize_code(query)
    bm25_scores = bm25.get_scores(query_tokens)

    # Unit ID -> BM25 rank (1-indexed)
    bm25_sorted_indices = sorted(range(len(units)), key=lambda i: bm25_scores[i], reverse=True)
    bm25_ranks: Dict[str, int] = {
        units[idx].id: rank + 1
        for rank, idx in enumerate(bm25_sorted_indices)
    }

    # 2. Dense Ranking
    embedder = get_embedding_service()
    query_vec = embedder.embed_query(query)

    dense_scores: List[float] = []
    for u in units:
        if u.embedding is not None and len(u.embedding) > 0:
            sim = cosine_similarity(query_vec, u.embedding)
        else:
            sim = 0.0
        dense_scores.append(sim)

    # Unit ID -> Dense rank (1-indexed)
    dense_sorted_indices = sorted(range(len(units)), key=lambda i: dense_scores[i], reverse=True)
    dense_ranks: Dict[str, int] = {
        units[idx].id: rank + 1
        for rank, idx in enumerate(dense_sorted_indices)
    }

    # 3. Reciprocal Rank Fusion (RRF constant C = 60)
    C = 60.0
    rrf_scored: List[Tuple[float, CodeUnit]] = []
    for u in units:
        r_bm25 = bm25_ranks.get(u.id, len(units) + 1)
        r_dense = dense_ranks.get(u.id, len(units) + 1)
        score = (1.0 / (C + r_bm25)) + (1.0 / (C + r_dense))
        rrf_scored.append((score, u))

    rrf_scored.sort(key=lambda x: x[0], reverse=True)
    top_units = rrf_scored[:k]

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
                score=round(score, 6),
                strategy="hybrid",
                commit_sha=project.commit_sha
            )
        )

    return results


def retrieve_hybrid_graph(
    project_id: str,
    query: str,
    k: int = 5,
    max_hops: int = 2,
    max_total: int = 10,
    db: Session = None
) -> List[Evidence]:
    """
    Hybrid retrieval with call graph expansion:
    Expands the top-k results with direct callers and callees (up to 2 hops, capped).
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        return []

    # Get baseline hybrid results
    seed_evidence = retrieve_hybrid(project_id, query, k=k, db=db)
    if not seed_evidence:
        return []

    results: List[Evidence] = list(seed_evidence)
    seen_unit_ids: Set[str] = {e.unit_id for e in results}

    current_frontier: Set[str] = set(seen_unit_ids)

    # 2-hop BFS expansion
    for hop in range(1, max_hops + 1):
        if len(results) >= max_total:
            break

        next_frontier: Set[str] = set()

        for unit_id in current_frontier:
            if len(results) >= max_total:
                break

            # Find outgoing calls (callees)
            outgoing_edges = db.query(Edge).filter(
                Edge.project_id == project_id,
                Edge.src_unit_id == unit_id,
                Edge.kind == "calls",
                Edge.dst_unit_id.isnot(None)
            ).all()

            # Find incoming calls (callers)
            incoming_edges = db.query(Edge).filter(
                Edge.project_id == project_id,
                Edge.dst_unit_id == unit_id,
                Edge.kind == "calls"
            ).all()

            neighbor_ids = [e.dst_unit_id for e in outgoing_edges] + [e.src_unit_id for e in incoming_edges]

            for nid in neighbor_ids:
                if nid and nid not in seen_unit_ids:
                    seen_unit_ids.add(nid)
                    next_frontier.add(nid)

                    neighbor_unit = db.query(CodeUnit).filter(CodeUnit.id == nid).first()
                    if neighbor_unit:
                        # Discount score by hop distance
                        discounted_score = round(results[0].score * (0.75 ** hop), 6)
                        results.append(
                            Evidence(
                                unit_id=neighbor_unit.id,
                                file_path=neighbor_unit.file_path,
                                name=neighbor_unit.name,
                                qualified_name=neighbor_unit.qualified_name,
                                kind=neighbor_unit.kind,
                                start_line=neighbor_unit.start_line,
                                end_line=neighbor_unit.end_line,
                                source=neighbor_unit.source,
                                score=discounted_score,
                                strategy="hybrid_graph",
                                commit_sha=project.commit_sha
                            )
                        )
                        if len(results) >= max_total:
                            break

        current_frontier = next_frontier
        if not current_frontier:
            break

    # Tag all items with strategy "hybrid_graph"
    for r in results:
        r.strategy = "hybrid_graph"

    return results[:max_total]
