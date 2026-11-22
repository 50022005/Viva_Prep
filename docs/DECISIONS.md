# Architecture & Technical Decisions Record (ADR)

## DEC-001: LLM Provider and Models Selection
- **Date**: 2026-11-21
- **Status**: Superseded for model IDs and pricing by DEC-006
- **Context**: viva question generation, answer scoring, and feedback require fast inference, JSON mode/schema support, and tool-calling capabilities under free-tier limits.
- **Decision**: 
  - Provider: Groq (OpenAI-compatible endpoint at `https://api.groq.com/openai/v1`).
  - Primary Model (`LLM_MODEL`): `llama-3.3-70b-versatile` (70B parameter open-weights model with excellent reasoning, strict JSON generation, and tool use).
  - Small / Fallback Model (`LLM_MODEL_SMALL`): `llama-3.1-8b-instant` (fast 8B model for latency/cost comparisons and high-throughput evaluation runs).
- **Cost Table Reference (as of Nov 2026)**:
  - `llama-3.3-70b-versatile`: \$0.59 / 1M prompt tokens, \$0.79 / 1M completion tokens.
  - `llama-3.1-8b-instant`: \$0.05 / 1M prompt tokens, \$0.08 / 1M completion tokens.

## DEC-002: Python Parsing Engine
- **Date**: 2026-11-21
- **Status**: Accepted
- **Context**: Section 3 allows tree-sitter or falling back to Python standard library `ast`. Tree-sitter binaries on Windows x64 often require native C build toolchains and grammar compilation that can fail across environments.
- **Decision**: Use Python's stdlib `ast` (with fallback-safe visitor) for parsing modules, classes, methods, functions, line spans, docstrings, call edges, and import resolution. This guarantees 100% deterministic, zero-dependency parsing across all platforms.

## DEC-003: Vector Database & pgvector Dialect Handling
- **Date**: 2026-11-21
- **Status**: Accepted
- **Context**: Section 4 mandates PostgreSQL 16 with `pgvector` for production/Docker. However, developer machines and CI smoke tests may lack a live PostgreSQL daemon.
- **Decision**: Define a custom SQLAlchemy `VectorType` that uses `pgvector.sqlalchemy.Vector(384)` on PostgreSQL dialect and JSON serialization on SQLite dialect. This allows tests to run smoothly on SQLite in-memory or file databases while executing natively with cosine/L2 vector index operators in PostgreSQL.

## DEC-004: Embeddings via fastembed (BAAI/bge-small-en-v1.5)
- **Date**: 2026-11-21
- **Status**: Accepted
- **Context**: Zero API cost embeddings with 384 dimensions.
- **Decision**: Standardize on `BAAI/bge-small-en-v1.5` via `fastembed` (ONNX runtime-backed, fast CPU execution). In isolated test environments with no internet access, provide a deterministic hash-based 384d mock vector generator to keep unit tests completely hermetic.

## DEC-005: Response Cache Architecture
- **Date**: 2026-11-21
- **Status**: Accepted
- **Context**: Prevent burning Groq rate limits during evaluation reruns while guaranteeing reproducible metrics.
- **Decision**: Implement an on-disk JSON/SQLite response cache keyed by `sha256(model + prompt_version + prompt + params)` in `eval/results/cache/`. The cache is strictly bypassed in live viva sessions (`production=True`).

## DEC-006: Verified Groq Model IDs
- **Date**: 2026-11-22
- **Status**: Accepted; supersedes DEC-001 model IDs
- **Context**: The prior Llama model IDs were not returned by the configured Groq account's models endpoint.
- **Decision**: Use `openai/gpt-oss-120b` as the primary model and `qwen/qwen3.8-27b` as the comparison model. Both IDs were available and passed a small live JSON/tool-compatibility request. The official Groq model page listed prices of $0.15/$0.60 per million input/output tokens for GPT-OSS 120B and $0.80/$4.00 for Qwen 3.8 27B on this date. Qwen is a preview model and may be withdrawn; verify the catalog before future runs.
- **Reference**: https://console.groq.com/docs/models
