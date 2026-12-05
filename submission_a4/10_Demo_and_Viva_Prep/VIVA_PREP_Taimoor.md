# Viva Prep — Taimoor Ahmad (23i-0639)

## Factual Git Summary (`git shortlog -sn --all` through `9f80321`)
- Repository commit counts: `rayyanazmat` (16), `50022005` (8), `Taimoor Ahmad` / `Taimoor` (6), `Copilot` (1).
- Taimoor's commits: `739d4b6`, `e398dc7`, `11b60a8`, `15b12bd`, `fac43d0`, `9f80321` (A4 documentation package, LaTeX/PDF generation, verification scripts, A3/A4 alignment).

## Rapid-Fire Q&A (Policy, Scoring, Modes, Evaluation, Written Work, Security)

1. **Q (Policy): How does VivaPrep decide whether to ask a follow-up or move to a new topic?**
   A: `backend/app/viva/policy.py` deterministically checks the turn outcome, follow-up count, and `topic_limit` to transition states without LLM control.
2. **Q (Scoring): How do you prevent LLM grading drift?**
   A: `assess.v2` only marks rubric key points and must supply verbatim quotes; deterministic code verifies quote presence and computes the numeric score and pass/partial/fail outcome. Failed checks flag `needs_review`.
3. **Q (Modes): How does Mutation Debugging work safely?**
   A: It applies in-memory AST mutations (comparison flips, range-bound increments, arg swaps, guard removals) and grades against a server-side deterministic key without ever altering indexed source files (`test_mutations.py`).
4. **Q (Modes): How are Timed Mock Vivas enforced?**
   A: Deadlines are stored and checked server-side; expired sessions automatically transition to timed-out and reject late answers with HTTP 409 (`test_timed_sessions.py`).
5. **Q (Modes): How does Version Comparison work?**
   A: Re-indexing at a new commit creates a separate versioned project row so old sessions stay pinned; comparing two versions reports changed units, affected questions, and per-category score deltas.
6. **Q (Evaluation): What is verified today vs. smoke-scale?**
   A: 68/68 backend tests, 13/13 functional acceptance cases, and 2/2 Playwright E2E journeys pass. AI evals (4 dev queries, 50 Qs with 0.80 fallback, 1 perf session at `$0.002527`) are smoke-scale awaiting 2-rater labels.
7. **Q (Evaluation): How is prompt injection tested?**
   A: `run_injection_eval.py` tests canary leakage and score drift across delimited untrusted inputs (`0.0` leak on 1 smoke case; scaling to 50+ cases is open).
8. **Q (Written Work): What is the unit cost and pricing story in the pitch?**
   A: Measured smoke session cost is `$0.002527` (8 Groq calls, `$0` local embeddings via `fastembed`), enabling high-margin university seat licenses.
9. **Q (Deployment): What observability does the admin page provide?**
   A: `/admin/observability` (gated by `ADMIN_TOKEN`) aggregates `llm_call` rows by purpose: sample count, median/p95 latency, cost, error rate, and fallback rate.
10. **Q (Security): How is multi-user data isolation enforced?**
    A: Every project/session read, answer, flag, and cascade delete verifies `owner_id` from the signed bearer JWT (`test_project_session_isolation_and_cascade_delete`).

