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
```

## Data Model

- `Project`: repository, pinned commit, report metadata, ingestion state.
- `CodeUnit`: parsed function, method, class, or module with exact source lines.
- `Edge`: caller/callee or import relationship.
- `ReportChunk`: report text indexed by section and page.
- `SessionModel`: difficulty, focus categories, topic limit, completion state.
- `Question`: category, difficulty, evidence unit IDs, key points, model metadata.
- `Turn`: student answer, key-point marks, outcomes, score, and feedback.
- `LLMCall`: purpose, model, tokens, latency, cost, and error status.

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
