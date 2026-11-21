# VivaPrep Build Progress

## Current State Summary
- **Phase**: Phase 1 - Scaffold (Passed Gate 1) -> Moving to Phase 2 (Ingestion)
- **What works**: Full repository layout, AGENTS.md, CLAUDE.md, docker-compose.yml, CI skeleton, SQLAlchemy models with pgvector & SQLite polymorphic compatibility, FastAPI `/health` endpoint (passed 200 OK), LLM client with rate limiter, response caching, cost tracking, and call logging. All 5 unit tests passing; ruff lint clean.
- **What is stubbed**: Ingestion pipeline (`ingest/`), Retrieval strategies (`retrieval/`), Viva generation and assessment (`viva/`).
- **Known bugs**: None.
- **Exact next step**: Execute Phase 2: Ingestion pipeline (`github.py`, `parser.py`, `callgraph.py`, `report.py`, `chunker.py`, `embed.py`, `indexer.py`) and verify on sample fixture repository.

## Task Log
- 2026-11-21 | Phase 1 | Initialized repository, created AGENTS.md and CLAUDE.md guidelines | Next: Create Docker Compose, DB models, config, and backend scaffold.
- 2026-11-21 | Phase 1 | Built database models, config, LLM client with rate limiter & response cache, logging, health endpoint, tests, CI skeleton | Gate 1 passed (tests 5/5 passed, ruff clean, /health OK) | Next: Phase 2 Ingestion pipeline.
