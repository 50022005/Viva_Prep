# VivaPrep Build Progress

## Current State Summary
- **Phase**: Phase 8 - Documentation (Frontend and evaluation milestones substantially implemented)
- **What works**:
  - **Phase 1 (Scaffold)**: Full project layout, AGENTS.md, CLAUDE.md, docker-compose.yml, PostgreSQL 16 with pgvector & SQLite fallback schema, CI workflow skeleton, settings configuration with published Groq pricing table, thread-safe rate limiter and response cache, LLM client, structured logging, `/health` endpoint (passed 200 OK).
  - **Phase 2 (Ingestion)**: Shallow clone/local git fetch with commit SHA resolution, AST parser extracting module/class/function/method units with exact line spans, docstrings, branching detection, call and import edge resolution, PyMuPDF report PDF chunker with section/page indexing, fastembed dense embeddings with BAAI/bge-small-en-v1.5 (384d), background indexing pipeline (`POST /projects`, `GET /projects/{id}`). Tested and verified on sample fixture repository (`sample_repo`).
  - **Phase 3 (Retrieval)**: Common unified retrieval interface `retrieve(project_id, query, k, strategy)` implementing all 4 strategies:
    1. `naive`: Fixed-size raw text chunks (~400 tokens) with dense embeddings only (baseline).
    2. `bm25`: Syntax-aware BM25 keyword matching over code units.
    3. `hybrid`: Reciprocal Rank Fusion (RRF, C=60) combining BM25 and dense embedding similarity.
    4. `hybrid_graph`: Hybrid RRF with 2-hop caller/callee call graph expansion and distance-based score discounting.
    All evidence items strictly formatted as `path:start-end @ <sha>`.
  - **Phase 4 (Question Generation & Assessment)**:
    - `viva/topic_selector.py`: Deterministic importance-scored topic selection with category rotation across all 6 CategoryEnum values and session deduplication.
    - `viva/validators.py`: 5-rule `validate_question()` validator enforcing enum bounds, 3–6 key points, evidence unit existence and line-span validity, verbatim 8-word span detection, and embedding-similarity near-duplicate guard.
    - `viva/question_gen.py`: LLM-driven question generator with agentic read-only tool calls (search_code, get_unit, get_callers, get_callees, read_report_section), retry loop against validators, and deterministic fallback template question. Persists to `Question` table with `evidence_unit_ids`, `key_points`, `prompt_version`, `model`.
    - `viva/assess.py`: Key-point assessment with quote verification (whitespace-normalised substring check), `compute_score_from_marks()` (covered=1.0, partial=0.5, missing=0.0, contradicted=−0.5, floored at 0.0), `derive_rule_outcome()` (4-row truth table), holistic baseline scorer for eval.
    - `viva/policy.py`: Deterministic adaptive policy — correct_complete→raise difficulty+new topic; incomplete→followup_probe; partially_correct→followup_correction with neighbour hint; conceptual_misunderstanding→followup_foundational at lower difficulty. At-most-2-follow-ups cap per topic; max_questions end-session guard.
    - `viva/report_gen.py`: Deterministic session report — overall_score, category_scores, difficulty_scores, missed_key_points with `path:lines @ sha` evidence refs, 3–5 revision topics by lowest average score.
    - `api/sessions.py`: `POST /sessions`, `GET /sessions/{id}`, `POST /sessions/{id}/answer`, `GET /sessions/{id}/report` fully wired.
    - LLM prompts: `question_gen.v1.md`, `assess.v1.md`, `followup_gen.v1.md`, `holistic.v1.md` — all written with untrusted-data delimiters and strict JSON output schemas.
  - **Test Suite**: 22/22 unit and integration tests passing (`pytest backend/tests -v`); 100% ruff clean (lint + format).
- **What is stubbed**:
  - Phase 7: Real benchmark execution and human rating labels.
  - Phase 9: Deployment and peer/human walkthrough tasks.
- **Phase 5 (Frontend)**: Next.js pages for project ingestion, viva setup, adaptive chat, evidence, report, and evaluation summary are implemented. The browser chat turn history now preserves submitted answers and the frontend build passes.
- **Phase 7 (Evaluation)**: Scripts, schemas, empty rating sheets, injection cases, and result fail-loud behavior are implemented. Numeric benchmarks remain `NOT COMPUTED` until repositories, human labels, and real runs are available.
- **Phase 8 (Docs)**: README, architecture, demo, AI declaration, walkthrough, and results status documents are present.
- **Known bugs**: Human-label datasets and pinned evaluation repositories are intentionally incomplete; live Docker validation requires Docker and a Groq credential.
- **Exact next step**: Complete real evaluation labels/runs and deployment tasks from HUMAN_TODO.md.

## Task Log
- 2026-11-21 | Phase 1 | Initialized repository, created AGENTS.md and CLAUDE.md guidelines | Next: Create Docker Compose, DB models, config, and backend scaffold.
- 2026-11-21 | Phase 1 | Built database models, config, LLM client with rate limiter & response cache, logging, health endpoint, tests, CI skeleton | Gate 1 passed (tests 5/5 passed, ruff clean, /health OK) | Next: Phase 2 Ingestion pipeline.
- 2026-11-21 | Phase 2 | Implemented GitHub fetch, AST parser, call graph resolver, PyMuPDF chunker, fastembed embeddings, and indexer; indexed fixture repository | Gate 2 passed (sample repo indexed, call edges verified, 9/9 tests passed) | Next: Phase 3 Retrieval engine.
- 2026-11-21 | Phase 3 | Implemented 4 retrieval strategies (naive, bm25, hybrid RRF, hybrid_graph expansion) under unified `retrieve` interface and smoke tests | Gate 3 passed (12/12 tests passed, ruff clean, all 4 strategies verified) | Next: Phase 4 Question generation.
- 2026-11-21 | Phase 4 | Implemented topic_selector, 5-rule validators, LLM question generator with tool-loop + fallback, key-point assessor with quote verification + score/rule-outcome derivation, deterministic adaptive policy (4-rule truth table, follow-up cap, difficulty stepping), session report generator, full sessions API, 4 LLM prompt files | Gate 4 passed (22/22 tests passed, ruff clean, 20 generated questions pass validators, E2E session API verified) | Next: Phase 5 Frontend.
- 2026-11-22 | Phase 5 | Verified and fixed Next.js project, viva, report, and results pages; corrected chat turn history and removed fabricated evaluation figures | Frontend production build passes | Next: Evaluation and documentation.
- 2026-11-22 | Phases 7-8 | Added evaluation schemas/scripts, safe NOT-COMPUTED handling, README, architecture, demo, walkthrough, AI declaration, and results status docs; updated CI and Docker browser API URL | Automated gates pass except human-label and real-run work intentionally remain pending | Next: Human tasks and deployment in HUMAN_TODO.md.
