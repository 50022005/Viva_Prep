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

## Assignment 4 additions and limits

`ingest/claim_extraction.py` asks the configured model to extract typed, checkable report statements. The
`POST /projects/{id}/analyze-report` endpoint verifies them with deterministic file, symbol, dependency, and
endpoint checks against the pinned checkout, then stores status, source chunk, evidence, and commit SHA.
`GET /projects/{id}/claims` returns that history, and the project page displays it. Contradicted report chunks
are filtered from question-generation report tools and candidate evidence. The separate
`POST /projects/{id}/conflicts` endpoint still accepts caller-supplied claims for direct checks.

Every logged model request receives a trace ID. Session requests attach a session ID through request context.
`GET /admin/observability` and `/admin/observability` show aggregate latency, cost, error/fallback rates,
models, and prompt versions; set `ADMIN_TOKEN` in production. This admin token is not user authentication.

Registration and login issue signed bearer tokens; project and session endpoints check the authenticated
user's ownership, and project deletion removes the owned record and its temporary artifacts. Set a strong
`JWT_SECRET` in production. The API tests still need to run on the supported Python 3.11 runtime, and the
authenticated deployment smoke flow needs credentials and a deployed environment. Full evaluation figures
also await the independent human labels documented in `HUMAN_TODO.md`.

Students can flag assessment feedback from a session turn. The item is stored without duplicating the
student's answer; the admin review queue shows its question, feedback summary, score, and student reason.
The admin API requires `ADMIN_TOKEN`. Model question generation uses the configured smaller model after
primary-model retries and then a deterministic code-grounded template. Failed assessment requests and
unverified answer quotes are surfaced as needing human review.

Private repository access is optional. An account can save one fine-grained GitHub token limited to the
repository with Contents: Read-only. The backend stores only Fernet ciphertext and uses the decrypted value
for the HTTPS clone request. Keep `GITHUB_TOKEN_ENCRYPTION_KEY` stable and backed up; changing it without
re-encrypting stored credentials makes them unavailable.
