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

- `/projects/{id}/analyze-report` extracts typed claims from report chunks, verifies file, Python symbol, dependency-manifest, and route claims deterministically against the pinned checkout, then stores them with evidence and commit SHA. `/projects/{id}/claims` returns saved results. The project page shows statuses and evidence. Question-generation report tools and candidate evidence omit chunks tied to contradicted claims. `/projects/{id}/conflicts` remains available for caller-supplied claims.
- `/admin/observability` aggregates model calls by purpose and reports median/p95 latency, cost, errors, fallback rate, models, and prompt versions. Production access requires `ADMIN_TOKEN`.
- CORS is configured by `CORS_ORIGINS`. Production Dockerfiles use non-root users and health checks. Compose schema creation runs from app startup; the repository does not yet have versioned Alembic migrations.
- Registration, login, signed bearer tokens, ownership checks for project/session reads and mutations, and project deletion are implemented. Auth and cross-user tests are in `backend/tests/test_auth_api.py`; rerun the API suite on Python 3.11 because this host's Python 3.14 Starlette TestClient hangs. Students can flag feedback into `review_queue`; the `/admin/review-queue` API and page require `ADMIN_TOKEN`. Assessment failures and failed quote verification are marked `needs_review`; question generation tries the configured smaller model before a deterministic evidence template. Configure strong `JWT_SECRET` and `ADMIN_TOKEN` values in production, and do not expose the service until the supported-runtime suite and deployment smoke flow pass.
- Users may save one GitHub token through `/auth/github-token`; it is Fernet-encrypted in `user_github_credential`, never returned, and injected into Git's HTTPS extraheader only during clone requests. The optional encryption key must be backed up securely. Create a fine-grained token restricted to the selected repository with Contents: Read-only.
- `scripts/smoke_deployed.py` runs health, registration, local-repo ingestion, one session answer, and project cleanup. It requires a small public Python repository through `--repo-url` or `VIVAPREP_SMOKE_REPO_URL`; the generated disposable account remains for operator cleanup.
