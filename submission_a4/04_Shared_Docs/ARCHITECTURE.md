# VivaPrep Architecture

```mermaid
flowchart LR
    UI[Next.js 15 Frontend] --> API[FastAPI Backend]
    API --> Ingest[Git + Python AST Ingestion]
    Ingest --> DB[(PostgreSQL 16 + pgvector / SQLite)]
    Ingest --> Index[CodeUnits + Edges + Embeddings]
    Index --> Retrieval[Naive / BM25 / Hybrid RRF / Graph]
    Retrieval --> Viva[Topic Selector + Question Agent]
    Viva --> LLM[Groq Provider]
    LLM --> Assess[Answer Assessor + Quote Check]
    Assess --> Policy[Deterministic Score & Policy]
    Policy --> Report[Session Report & Revision Plan]
    API --> Conflict[Typed Report-Claim Checker]
    API --> Observe[LLM Telemetry & Review Queue]
```

## AI vs. Deterministic Control Matrix

| Responsibility | Module / Mechanism | Control |
|---|---|---|
| AST parsing & call graph | `backend/app/ingest/parser.py`, `callgraph.py` | Deterministic |
| Hybrid + graph retrieval | `backend/app/retrieval/bm25.py`, `embed.py`, `hybrid.py` | Deterministic |
| Evidence span & citation checks | `backend/app/viva/validators.py` | Deterministic |
| Score, outcome & server timers | `backend/app/viva/assess.py`, `policy.py` | Deterministic |
| Mutation debugging keys | In-memory AST operators | Deterministic |
| Report claim checkout check | `backend/app/ingest/report.py` | Deterministic |
| Viva question & follow-up text | Groq (`question_gen.v2`, `followup_gen.v2`) | AI Proposal |
| Key-point marks & feedback | Groq (`assess.v2`) | AI + Quote Verification |
| Report claim extraction | Groq (`report_claim_extraction.v1`) | AI Proposal |

