import logging
from typing import List, Optional

from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.retrieval.base import Evidence
from app.retrieval.bm25 import retrieve_bm25
from app.retrieval.hybrid import retrieve_hybrid, retrieve_hybrid_graph
from app.retrieval.naive import retrieve_naive

logger = logging.getLogger("vivaprep.retrieval")

STRATEGIES = {
    "naive": retrieve_naive,
    "bm25": retrieve_bm25,
    "hybrid": retrieve_hybrid,
    "hybrid_graph": retrieve_hybrid_graph,
}


def retrieve(
    project_id: str,
    query: str,
    k: int = 5,
    strategy: str = "hybrid_graph",
    db: Optional[Session] = None
) -> List[Evidence]:
    """
    Common unified retrieval interface across all four strategies:
    - 'naive': Fixed-size raw text chunks (~400 tokens) with dense embeddings only
    - 'bm25': Syntax-aware BM25 keyword matching over code units
    - 'hybrid': Reciprocal Rank Fusion of BM25 + dense vector similarity
    - 'hybrid_graph': Hybrid retrieval with 2-hop caller/callee call graph expansion
    """
    if strategy not in STRATEGIES:
        valid_opts = list(STRATEGIES.keys())
        raise ValueError(f"Unknown retrieval strategy '{strategy}'. Valid options: {valid_opts}")

    should_close = False
    if db is None:
        db = SessionLocal()
        should_close = True

    try:
        retrieval_fn = STRATEGIES[strategy]
        results = retrieval_fn(project_id=project_id, query=query, k=k, db=db)
        logger.info(
            f"Retrieved {len(results)} evidence items for project {project_id} "
            f"using '{strategy}' (query: '{query[:40]}...')"
        )
        return results
    finally:
        if should_close:
            db.close()
