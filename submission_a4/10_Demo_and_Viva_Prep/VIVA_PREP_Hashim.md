# Viva Prep — Hashim Rahim (23i-0028)

## Factual Git Summary (`git shortlog -sn --all` through `9f80321`)
- Repository commit counts: `rayyanazmat` (16), `50022005` (8), `Taimoor Ahmad` / `Taimoor` (6), `Copilot` (1).
- Hashim's commits (`50022005`): `d85baca`, `da20435`, `e981df4`, `9a10553`, `7d15148`, `45ef668`, `7a4bf40` (ingestion, retrieval, viva generation/policy, evaluation harness, A3 submission docs).

## Rapid-Fire Q&A (Architecture, AI, Evaluation, Written Work, Deployment, Security)

1. **Q (Architecture): What does "AI proposes, deterministic code decides" mean in VivaPrep?**
   A: The LLM proposes questions, key-point marks, and feedback text, while Python code deterministically parses ASTs, builds call graphs, validates line spans/quotes, computes scores, enforces timers, and controls state transitions.
2. **Q (Architecture): Why Python stdlib `ast` instead of Tree-sitter?**
   A: Per `DEC-002`, stdlib `ast` guarantees zero-dependency, deterministic parsing across Linux/Windows/CI without native C toolchain failures.
3. **Q (Retrieval): How does `hybrid_graph` retrieval work?**
   A: It fuses BM25 lexical scores and 384d `BAAI/bge-small-en-v1.5` cosine similarity via Reciprocal Rank Fusion (RRF), then expands top hits by 1-hop caller/callee edges.
4. **Q (AI): Why `openai/gpt-oss-120b` on Groq and what happens if it fails?**
   A: Fast JSON/tool calling at `$0.15/$0.60` per 1M tokens (`DEC-006`). On validation/provider failure, question gen falls back to `qwen/qwen3.8-27b` and then a deterministic evidence template.
5. **Q (AI): How does the report-code conflict checker work?**
   A: `report_claim_extraction.v1` extracts typed file, symbol, dependency, and endpoint claims from delimited PDF chunks; deterministic code checks them against the pinned checkout and excludes contradicted chunks from Q-gen.
6. **Q (Evaluation): Why are several metrics in `RESULTS.md` marked `AWAITING_HUMAN_LABELS`?**
   A: Per `AGENTS.md`, scripts never fabricate numbers. Smoke runs exist (4 dev retrieval queries, 50 Qs, 1 perf session), but blind 2-rater human labels are still pending.
7. **Q (Evaluation): What happened in the model comparison run?**
   A: `qwen/qwen3.8-27b` failed with Groq HTTP 429 output-token throughput limits (`model_comparison_summary.json`), so no winner is claimed.
8. **Q (Written Work): What is the difference between VivaPrep and an authorship detector?**
   A: VivaPrep measures *implementation understanding* (explaining, tracing, debugging code), not who typed the code.
9. **Q (Deployment): How does the DB work in both local tests and production?**
   A: `DEC-003` uses a custom `VectorType`: native `pgvector.sqlalchemy.Vector(384)` on PostgreSQL 16 and JSON serialization on SQLite for hermetic tests.
10. **Q (Security): How are private GitHub tokens and untrusted repos secured?**
    A: GitHub tokens are Fernet-encrypted in `user_github_credential`, never returned by the API, and injected only into HTTPS clone headers. Repo/student inputs are wrapped in delimiters with read-only tools; Gitleaks found 0 secrets across 21 commits.

