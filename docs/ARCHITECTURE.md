# VivaPrep Architecture

```mermaid
flowchart LR
    UI[Next.js frontend] --> API[FastAPI]
    API --> Ingest[Git + AST ingestion]
    Ingest --> DB[(PostgreSQL / SQLite)]
    Ingest --> Index[Code units + embeddings]
    Index --> Retrieval[Naive / BM25 / Hybrid / Graph]
    Retrieval --> Viva[Topic selector + question agent]
    Viva --> LLM[Groq provider]
    LLM --> Assess[Answer assessor]
    Assess --> Policy[Deterministic policy]
    Policy --> Report[Session report]
    Report --> UI
    API --> Conflict[Typed claim checker]
    API --> Observe[LLM observability]
```

## Data Model

- `User`: normalized email and salted password hash.
- `Project`: repository, pinned commit, checkout path, report metadata, ingestion state, and optional owner relation for legacy rows.
- `CodeUnit`: parsed function, method, class, or module with exact source lines.
- `Edge`: caller/callee or import relationship.
- `ReportChunk`: report text indexed by section and page.
- `SessionModel`: difficulty, focus categories, topic limit, completion state.
- `Question`: category, difficulty, evidence unit IDs, key points, model metadata.
- `Turn`: student answer, key-point marks, outcomes, score, and feedback.
- `LLMCall`: trace ID, optional session ID, purpose, model, prompt version, tokens, latency, cost, error, and fallback flag.

## AI vs Deterministic Code

| Function | Responsible component | Deterministic or AI |
|---|---|---|
| Parse repository and resolve calls | AST and graph modules | Deterministic |
| Validate evidence and line spans | Question validators | Deterministic |
| Retrieve candidates | BM25, embeddings, RRF, graph expansion | Deterministic |
| Write viva questions | Groq with read-only evidence tools | AI proposal |
| Assess key points | LLM marks, code verifies quotes | Mixed |
| Compute score and outcome | Assessment post-processing | Deterministic |
| Select follow-up/new topic | Adaptive policy | Deterministic |
| Generate feedback text | Assessment prompt | AI proposal |
| Build report | Report generator | Deterministic |

## Assignment 4 additions and limits

- `/projects/{id}/conflicts` checks caller-supplied typed claims against the indexed pinned checkout. File, Python symbol, dependency-manifest, and route checks are deterministic. Model-based claim extraction, persisted claim history, and filtering contradicted claims from generated questions are not implemented yet.
- `/admin/observability` aggregates model calls by purpose and reports median/p95 latency, cost, errors, fallback rate, models, and prompt versions. Production access requires `ADMIN_TOKEN`.
- CORS is configured by `CORS_ORIGINS`. Production Dockerfiles use non-root users and health checks. Compose schema creation runs from app startup; the repository does not yet have versioned Alembic migrations.
- Registration, login, signed bearer tokens, ownership checks for project/session reads and mutations, and project deletion are implemented. Auth and cross-user tests are in `backend/tests/test_auth_api.py`; rerun the API suite on Python 3.11 because this host's Python 3.14 Starlette TestClient hangs. Review-queue storage remains open. Configure a strong `JWT_SECRET` in production, and do not expose the service until the supported-runtime suite and deployment smoke flow pass.
