# VivaPrep Build Progress

## Current State Summary
- **Phase**: Phase 2 - Ingestion (Passed Gate 2) -> Moving to Phase 3 (Retrieval)
- **What works**:
  - Full ingestion pipeline: git clone/fetch with commit resolution, AST parsing of Python modules/classes/functions/methods with line spans and docstrings, call graph and import edge resolution, PyMuPDF report PDF chunking with section and page mapping, fastembed dense embeddings with BAAI/bge-small-en-v1.5 (384d), and database indexing.
  - Project API (`POST /projects`, `GET /projects/{id}`) with background task indexing.
  - Verified on sample fixture repository (`sample_repo`): 8 code units, 19 call/import edges resolved, 2 report chunks indexed.
  - All 9 unit and integration tests passing; ruff lint clean.
- **What is stubbed**:
  - Retrieval engine (`retrieval/bm25.py`, `retrieval/naive.py`, `retrieval/hybrid.py`).
  - Viva question generation, assessment, and policy (`viva/`).
- **Known bugs**: None.
- **Exact next step**: Execute Phase 3: Implement the 4 retrieval strategies (`naive`, `bm25`, `hybrid`, `hybrid_graph`) with common `retrieve(project_id, query, k)` interface and verify through smoke tests.

## Task Log
- 2026-11-21 | Phase 1 | Initialized repository, created AGENTS.md and CLAUDE.md guidelines | Next: Create Docker Compose, DB models, config, and backend scaffold.
- 2026-11-21 | Phase 1 | Built database models, config, LLM client with rate limiter & response cache, logging, health endpoint, tests, CI skeleton | Gate 1 passed (tests 5/5 passed, ruff clean, /health OK) | Next: Phase 2 Ingestion pipeline.
- 2026-11-21 | Phase 2 | Implemented GitHub fetch, AST parser, call graph resolver, PyMuPDF chunker, fastembed embeddings, and indexer; indexed fixture repository | Gate 2 passed (sample repo indexed, call edges verified, 9/9 tests passed) | Next: Phase 3 Retrieval engine.
