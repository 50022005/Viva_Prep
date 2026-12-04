# VivaPrep Assignment 4 Progress

Read `AGENTS.md`, then continue with the first unfinished item below.

## Status

This build pass prepared deployment, security scanning, bounded input handling, model call observability, and an initial deterministic report/code claim checker. Registration/login, signed bearer-token authentication, project/session ownership checks, deletion, and a first isolation test suite are implemented. Assignment 4 is **not complete**: public deployment, full-scale evaluation, supervisor decisions, independent ratings, and member contributions remain open.

| Phase | Status | Evidence / remaining gate |
|---|---|---|
| 0. Assignment 3 gaps | Locally verified | Production Compose images build and all three services start healthy. `/health` reports `status=ok` and a connected database; the production frontend responds HTTP 200. This is a local smoke gate, not provider deployment. |
| 1. Hardening/engineering | Partial | CORS allow-list, bounded inputs, production GitHub URL restriction, timeouts, trace/session logging, observability API/page, production images, CI secret scanning/GHCR publishing, bearer auth, ownership/deletion, encrypted per-user GitHub tokens, review queue, fallbacks and needs-review are implemented. Live Compose observability returns authorized metrics and rejects unauthenticated access; the empty local database reported 0 calls. Gitleaks scanned 21 commits with no leaks. Provider deployment remains open. |
| 2. Core product/F7 | Partial | LLM report-claim extraction, deterministic pinned-commit checks, persisted claims/evidence, project-page display, and contradicted-chunk filtering in question generation implemented. Added re-index-at-commit API/UI and per-project version listing; each version gets its own project row/index, so existing sessions remain pinned and readable. Route tests verify version listing, session preservation, duplicate-commit rejection, and owner isolation. Still needs broad planted-conflict fixture coverage and supported-runtime full suite. Difficulty/focus already exists. |
| 3. Explain/mutation | Complete | Explain mode creates an assessed session for a selected indexed function, with caller/callee context and existing follow-ups. Mutation debugging supports comparison flips, range-bound increments, argument swaps, and removal of raise guards in memory only; answer keys are deterministic and stored server-side. Browser paths and tests verify each operator, grading, and unchanged indexed source. |
| 4. Mock viva/question bank/progress/plan/versions | Partial | Version creation/history, question bank, progress, deterministic ranking, timed viva, and version comparison are implemented. Revision-plan explanations use a registered LLM component, validate citations against exact indexed references, and visibly fall back to deterministic evidence-only text on provider/schema failure. Local API/browser regression passes; deployed verification remains open. |
| 5. JavaScript/TypeScript | Deferred proposal | No implementation or JS/TS benchmark. Supervisor agreement required before treating it as dropped. |
| 6. Scaled evaluation | Partial | Offline scoring refresh confirms 100 question candidates but 0 rated; answer and follow-up sheets each have 1 row and 0 ratings. Failure analysis reports 69 failures, all unlabeled. Fixture smoke runs are not benchmark evidence; two-rater labels, multi-repo data, alternatives and required robustness/performance runs remain open. |
| 7. Functional suite | Partial | The manifest-backed suite passes 13/13 cases, including two Playwright journeys against the production Compose frontend. CI installs Chromium and runs frontend lint/type checks and the functional runner. The original proposal acceptance criteria are absent, so proposal-specific coverage cannot yet be certified. |
| 8. Deployment preparation | Partial | Production Compose build/start and local health/browser smoke pass. The smoke script performs registration, ingestion, one viva answer, and project cleanup when given a small public Python repository. Public deployment and deployed smoke execution still need credentials and a deployment environment. |
| 9. Repository facts | Partial | A4 plan, scope changes, eval design, inventory and deployment docs added. Architecture/walkthrough updated; `docs/openapi.json` generated from the current FastAPI app schema. Fetch it from the deployed API after deployment. |

## Validation from this pass

- Python 3.11 backend suite: **68 passed** (18.10s); only third-party deprecation/future warnings.
- Manifest-backed functional suite: **13/13 passed**; per-case outcomes and run metadata are in `eval/results/functional.json`.
- Playwright against the production Compose frontend: **2/2 passed** (registration/input validation and dashboard/mutation journey).
- Frontend ESLint and `tsc --noEmit` pass; Ruff check and formatting pass for changed Python files; `git diff --check` passes.
- Production Compose images built; database, backend, and frontend reached healthy state. Live smoke returned HTTP 200 for `/health` with DB connected, HTTP 200 for the frontend, 401 for unauthenticated observability, and authorized observability metrics for the locally empty model-call table.
- Gitleaks full-history scan: **21 commits scanned, no leaks found**. CI also retains its full-history scan action.
- The latest remote CI run is for the older remote branch head and failed at Ruff; the complete local Ruff check now passes. The local branch is 12 commits ahead of its remote tracking branch, with additional uncommitted changes, so CI must be rerun after an authorized push.
- Score-only evaluation refreshes were performed without generating candidates or filling labels. `docs/RESULTS.md` was regenerated from evaluation result files. Benchmark caveats remain: existing retrieval/question/scoring/robustness/performance runs are smoke scale and human labels are still missing.

## Results caution

`docs/RESULTS.md` contains only script-produced values, many of which are explicitly smoke runs or awaiting labels. In particular: retrieval has four fixture queries, question candidates lack human ratings and show a high fallback rate, the model comparison failed with HTTP 429, injection has one case, performance has one session, and all 69 failures are unlabeled. Do not describe these as completed benchmark results.

## Next steps

1. Obtain the original proposal criteria and supervisor feedback; map all criteria and record the JS/TS scope decision.
2. Verify the complete CI workflow on the project’s GitHub branch; local tests and workflow configuration do not prove a remote run passed.
3. Have two independent raters complete blind sheets, then run held-out evaluations, 50+ injection cases, and at least 200 production-like requests.
4. Deploy with human credentials, fetch the live OpenAPI schema, and run the authenticated public smoke test.
5. Finalize repository facts, AI declaration/inventory, team member contributions, and defense walkthrough.
