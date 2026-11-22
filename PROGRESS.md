# VivaPrep Build Progress

## Current State Summary
- **Phase**: Phases 1-8 implemented; Phase 7 has fixture smoke results but still needs human-rated test runs.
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
  - **Test Suite**: 31 backend tests pass, and repository-configured Ruff lint/format checks pass for the changed Python surface.
- **Phase 7 (Evaluation)**: Runners now cover retrieval, question generation, answer candidates/scoring, follow-ups, prompt injection, model comparison, latency/cost, agreement, and failure analysis. A four-query fixture dev retrieval run, one question/baseline pair, one follow-up candidate, one injection case, and one live performance session produced script-generated summaries in `docs/RESULTS.md`. These are smoke results, not held-out or human-rated benchmarks. Model comparison was blocked by Groq HTTP 429; full candidate sets and human labels remain pending.
- **What is still blocked**:
  - Phase 7: 6-8 reviewed pinned repositories, 50 labeled retrieval queries, 50 question ratings, 50 answer ratings, 50 follow-up ratings, and human failure taxonomy.
  - Phase 9: Docker/browser validation, deployment, peer walkthroughs/member commits, supervisor approval, and defense preparation.
- **Phase 5 (Frontend)**: Next.js pages for project ingestion, viva setup, adaptive chat, evidence, report, and evaluation summary are implemented. The browser chat turn history now preserves submitted answers and the frontend build passes.
- **Phase 8 (Docs)**: README, architecture, demo, AI declaration, walkthrough, and results status documents are present.
- **Known blockers**: Human labels and pinned repositories are incomplete. Docker is not installed in the current environment. Groq account quota needs review after a comparison run received HTTP 429.
- **Exact next step**: Follow the generated rating sheets and remaining human/deployment actions in HUMAN_TODO.md; rerun comparison after confirming quota.

## Task Log
- 2026-11-21 | Phase 1 | Initialized repository, created AGENTS.md and CLAUDE.md guidelines | Next: Create Docker Compose, DB models, config, and backend scaffold.
- 2026-11-21 | Phase 1 | Built database models, config, LLM client with rate limiter & response cache, logging, health endpoint, tests, CI skeleton | Gate 1 passed (tests 5/5 passed, ruff clean, /health OK) | Next: Phase 2 Ingestion pipeline.
- 2026-11-21 | Phase 2 | Implemented GitHub fetch, AST parser, call graph resolver, PyMuPDF chunker, fastembed embeddings, and indexer; indexed fixture repository | Gate 2 passed (sample repo indexed, call edges verified, 9/9 tests passed) | Next: Phase 3 Retrieval engine.
- 2026-11-21 | Phase 3 | Implemented 4 retrieval strategies (naive, bm25, hybrid RRF, hybrid_graph expansion) under unified `retrieve` interface and smoke tests | Gate 3 passed (12/12 tests passed, ruff clean, all 4 strategies verified) | Next: Phase 4 Question generation.
- 2026-11-21 | Phase 4 | Implemented topic_selector, 5-rule validators, LLM question generator with tool-loop + fallback, key-point assessor with quote verification + score/rule-outcome derivation, deterministic adaptive policy (4-rule truth table, follow-up cap, difficulty stepping), session report generator, full sessions API, 4 LLM prompt files | Gate 4 passed (22/22 tests passed, ruff clean, 20 generated questions pass validators, E2E session API verified) | Next: Phase 5 Frontend.
- 2026-11-22 | Phase 5 | Verified and fixed Next.js project, viva, report, and results pages; corrected chat turn history and removed fabricated evaluation figures | Frontend production build passes | Next: Evaluation and documentation.
- 2026-11-22 | Phases 7-8 | Added evaluation schemas/scripts, safe NOT-COMPUTED handling, README, architecture, demo, walkthrough, AI declaration, and results status docs; updated CI and Docker browser API URL | Automated gates pass except human-label and real-run work intentionally remain pending | Next: Human tasks and deployment in HUMAN_TODO.md.
- 2026-11-22 | Phase 7 | Added isolated fixture evaluation runs, Groq tool-call/JSON compatibility fixes, rating-sheet outputs, results API summaries, and generated results documentation | 4-query dev retrieval, 1 question/baseline pair, 1 follow-up, 1 injection case, and 1 performance session computed; human labels remain pending; model comparison hit Groq HTTP 429 | Next: confirm quota, complete larger runs and human ratings.
- 2026-11-22 | Validation | Ran the complete backend suite, changed-file Ruff checks, Python compilation, and frontend production build | 31 backend tests pass; Ruff and frontend build pass; Docker Compose could not be exercised because Docker is unavailable | Next: install/enable Docker, confirm Groq quota, and complete human/deployment gates.
