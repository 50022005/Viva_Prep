# VivaPrep Build Progress

## Current State Summary
- **Phase**: Phase 3 - Retrieval (Passed Gate 3) | Target Milestone Completed (Phases 1 to 3)
- **What works**:
  - **Phase 1 (Scaffold)**: Full project layout, AGENTS.md, CLAUDE.md, docker-compose.yml, PostgreSQL 16 with pgvector & SQLite fallback schema, CI workflow skeleton, settings configuration with published Groq pricing table, thread-safe rate limiter and response cache, LLM client, structured logging, `/health` endpoint (passed 200 OK).
  - **Phase 2 (Ingestion)**: Shallow clone/local git fetch with commit SHA resolution, AST parser extracting module/class/function/method units with exact line spans, docstrings, branching detection, call and import edge resolution, PyMuPDF report PDF chunker with section/page indexing, fastembed dense embeddings with BAAI/bge-small-en-v1.5 (384d), background indexing pipeline (`POST /projects`, `GET /projects/{id}`). Tested and verified on sample fixture repository (`sample_repo`).
  - **Phase 3 (Retrieval)**: Common unified retrieval interface `retrieve(project_id, query, k, strategy)` implementing all 4 strategies:
    1. `naive`: Fixed-size raw text chunks (~400 tokens) with dense embeddings only (baseline).
    2. `bm25`: Syntax-aware BM25 keyword matching over code units.
    3. `hybrid`: Reciprocal Rank Fusion (RRF, C=60) combining BM25 and dense embedding similarity.
    4. `hybrid_graph`: Hybrid RRF with 2-hop caller/callee call graph expansion and distance-based score discounting.
    All evidence items strictly formatted as `path:start-end @ <sha>`.
  - **Test Suite**: 12/12 unit and integration tests passing (`pytest backend/tests -v`); 100% ruff clean.
- **What is stubbed**:
  - Phase 4: Viva Question Generation (`viva/question_gen.py`, `viva/validators.py`).
  - Phase 5: Answer Assessment and Adaptive Policy (`viva/assess.py`, `viva/policy.py`, `viva/report_gen.py`).
  - Phase 6: Next.js Frontend.
  - Phase 7: Evaluation harness and datasets.
- **Known bugs**: None.
- **Exact next step**: Begin Phase 4 (Question Generation & Deterministic Validators).

## Task Log
- 2026-11-21 | Phase 1 | Initialized repository, created AGENTS.md and CLAUDE.md guidelines | Next: Create Docker Compose, DB models, config, and backend scaffold.
- 2026-11-21 | Phase 1 | Built database models, config, LLM client with rate limiter & response cache, logging, health endpoint, tests, CI skeleton | Gate 1 passed (tests 5/5 passed, ruff clean, /health OK) | Next: Phase 2 Ingestion pipeline.
- 2026-11-21 | Phase 2 | Implemented GitHub fetch, AST parser, call graph resolver, PyMuPDF chunker, fastembed embeddings, and indexer; indexed fixture repository | Gate 2 passed (sample repo indexed, call edges verified, 9/9 tests passed) | Next: Phase 3 Retrieval engine.
- 2026-11-21 | Phase 3 | Implemented 4 retrieval strategies (naive, bm25, hybrid RRF, hybrid_graph expansion) under unified `retrieve` interface and smoke tests | Gate 3 passed (12/12 tests passed, ruff clean, all 4 strategies verified) | Next: Phase 4 Question generation.
