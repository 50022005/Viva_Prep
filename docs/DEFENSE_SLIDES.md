# VivaPrep Defense Slides

## 1. Problem and Objective

- Students need practice explaining real implementation decisions.
- Generic interview questions can be disconnected from repository evidence.
- VivaPrep pins a repository, retrieves relevant code, asks evidence-grounded questions, and adapts follow-ups.

## 2. System Scope

- GitHub repository and optional PDF report ingestion.
- Python AST parsing for modules, classes, functions, methods, line spans, and call relationships.
- Four retrieval strategies: naive, BM25, hybrid RRF, and hybrid graph.
- Evidence-grounded question generation, deterministic assessment, policy, and reporting.
- Next.js frontend and FastAPI backend.

## 3. Architecture

- Frontend → FastAPI → ingestion/retrieval/viva services.
- PostgreSQL with pgvector in production; SQLite fallback for local tests.
- Groq LLM calls are logged with purpose, model, prompt version, tokens, latency, cost, and errors.
- Repository content and student answers are wrapped in untrusted-data delimiters.
- Read-only evidence tools are capped by a per-generation call budget.

## 4. AI vs Deterministic Responsibility

| Responsibility | Component |
|---|---|
| Repository parsing and graph resolution | Deterministic |
| Candidate retrieval | Deterministic |
| Question and feedback text | LLM proposal |
| Evidence existence and quote verification | Deterministic |
| Key-point score and rule outcome | Deterministic |
| Adaptive next action | Deterministic |
| Final session report values | Deterministic |

## 5. Verified Implementation Status

- 31 backend tests pass.
- Ruff formatting/lint checks pass for the changed Python surface.
- Frontend production build passes.
- The fixture repository indexes 8 code units and 19 call edges.
- Groq primary model: `openai/gpt-oss-120b`.
- Groq comparison model: `qwen/qwen3.8-27b`.

## 6. Evaluation Evidence

The four-query fixture retrieval smoke run produced:

| Strategy | Recall@5 | MRR | nDCG@5 |
|---|---:|---:|---:|
| Naive | 0.500 | 0.500 | 0.500 |
| BM25 | 1.000 | 0.833 | 0.875 |
| Hybrid | 1.000 | 1.000 | 1.000 |
| Hybrid graph | 1.000 | 1.000 | 1.000 |

This is a fixture smoke benchmark, not a held-out test set.

## 7. Question and Safety Smoke

- A live question-generation sample produced one grounded pipeline question and no validator fallback.
- The whole-repository baseline was accepted as valid.
- One injection case produced zero canary exposure in question and assessment outputs.
- The one-case sample showed zero mean absolute score change after injection.
- Human quality ratings remain pending.

## 8. Performance Smoke

- One fixture session recorded a 28.931-second question-generation component median.
- Assessment median latency was 15.570 seconds.
- Policy was 3.214 milliseconds.
- The run used 8 LLM calls and an equivalent configured cost of USD 0.002527.
- These are single-run fixture values, not throughput guarantees.

## 9. Remaining Risks and Honest Limitations

- Human ground-truth labels and independent raters are not yet complete.
- The 6–8 repository cross-repository benchmark is pending.
- Qwen model comparison is blocked by Groq HTTP 429 output-throughput limits.
- Docker and public deployment have not been browser-tested in this environment.
- Team member commits and peer walkthroughs remain to be completed.

## 10. Expected Questions

1. How is the evidence quote verified?
2. How does the adaptive policy prevent unlimited follow-ups?
3. Why is the report score deterministic?
4. Why is response caching disabled in production viva sessions?
5. How does graph-expanded retrieval work?
6. What happens if the LLM returns invalid JSON or a forbidden evidence unit?
7. Why is the fixture metric not presented as a course benchmark?
8. How are prompt-injection cases isolated from application instructions?
