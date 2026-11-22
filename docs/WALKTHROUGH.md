# VivaPrep Walkthrough

## Ingestion

`github.py` clones or reads the repository and resolves the pinned commit. `parser.py` uses Python AST to
extract code units and exact line spans. `callgraph.py` resolves calls and imports. `chunker.py` extracts
PDF report sections. `indexer.py` persists units and embeddings. Tradeoff: stdlib AST is portable but only
supports Python, not JavaScript or other languages.

Likely questions:

1. Why is AST used instead of tree-sitter? Answer: deterministic portability and stdlib fallback.
2. How are exact evidence lines guaranteed? The parser records AST line spans and question validation checks units.
3. How are imports resolved? The call graph resolves names within modules and functions.
4. How are embeddings stored? The vector custom type serializes JSON for SQLite and pgvector for PostgreSQL.
5. What happens during ingestion failure? The project status becomes failed and the API exposes it.

## Retrieval

The unified interface dispatches naive, BM25, hybrid RRF, or graph-expanded retrieval. Graph expansion adds
two-hop callers/callees with discounted scores. Tradeoffs include retrieval latency and possible noisy neighbors.

## Questions and Validation

The topic selector rotates categories and avoids session duplicates. The question agent can use read-only evidence
tools. Deterministic validators enforce enum bounds, key-point count, evidence existence, line validity, and duplicate
guarding. A template fallback is used if generation or validation fails.

## Assessment and Policy

The assessor asks the model for key-point marks and quotes. Code verifies quote substrings, downgrades hallucinated
quotes, computes scores, and derives rule outcomes. The policy then chooses probing, correction, foundational,
new-topic, or end-session actions with a two-follow-up cap.

## Reporting

The report generator calculates category and difficulty averages and identifies lowest-performing revision units.
No AI text is used to decide those values.

## Frontend

The Next.js pages cover ingestion, viva configuration, chat-style answers, evidence display, and report viewing.
