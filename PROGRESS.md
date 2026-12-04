# VivaPrep Assignment 4 Progress

Read `AGENTS.md`, then continue with the first unfinished item below.

## Status

This build pass prepared deployment, security scanning, bounded input handling, model call observability, and an initial deterministic report/code claim checker. Registration/login, signed bearer-token authentication, project/session ownership checks, deletion, and a first isolation test suite are now implemented. Assignment 4 is **not complete**: the full backend API suite, live deployment smoke flow, and remaining project requirements are still open.

| Phase | Status | Evidence / remaining gate |
|---|---|---|
| 0. Assignment 3 gaps | Partial | Fixed Compose's call to nonexistent Alembic config. Base and production Compose configs validate with deployment variables. Frontend build, ESLint, and TypeScript checks pass using temporary Node 20.20.2. The backend lock had Python 3.12-only NumPy/NetworkX pins and an editable package entry that broke Docker installation; those were corrected. TestClient-backed API requests still stall in this host. Docker daemon is inaccessible. |
| 1. Hardening/engineering | Partial | CORS allow-list, report bounds/type checks, GitHub URL restriction in production, model timeouts, trace/session fields, observability API/page, multi-stage non-root images, CI gitleaks action, GHCR publishing, signed bearer auth, ownership checks, deletion, encrypted per-user GitHub tokens, protected feedback review queue, smaller-model/template fallback, and assessment needs-review state added. Focused feature tests pass. Frontend automated tests, provider deploy command, and full-history secret scan remain open. |
| 2. Core product/F7 | Partial | LLM report-claim extraction, deterministic pinned-commit checks, persisted claims/evidence, project-page display, and contradicted-chunk filtering in question generation implemented. Added re-index-at-commit API/UI and per-project version listing; each version gets its own project row/index, so existing sessions remain pinned and readable. Route tests verify version listing, session preservation, duplicate-commit rejection, and owner isolation. Still needs broad planted-conflict fixture coverage and supported-runtime full suite. Difficulty/focus already exists. |
| 3. Explain/mutation | Complete | Explain mode creates an assessed session for a selected indexed function, with caller/callee context and existing follow-ups. Mutation debugging supports comparison flips, range-bound increments, argument swaps, and removal of raise guards in memory only; answer keys are deterministic and stored server-side. Browser paths and tests verify each operator, grading, and unchanged indexed source. |
| 4. Mock viva/question bank/progress/plan/versions | Partial | Version creation/history, question bank with missed/category/function filters and commit-pinned evidence, category/difficulty progress aggregation, deterministic revision plan, timed viva with server-enforced deadline/countdown/per-question report, and version comparison are implemented. Comparison reports added/removed/changed units, affected past questions, and per-category score deltas; changed questions can be re-asked against the newer commit. A generated LLM explanation for the revision plan remains. |
| 5. JavaScript/TypeScript | Deferred proposal | No implementation or JS/TS benchmark. Supervisor agreement required before treating it as dropped. |
| 6. Scaled evaluation | Partial | Harness and candidate artifacts exist; run metadata stamping added to common output helpers. Current dataset is fixture smoke scale; human labels, multi-repo data, alternatives and required robustness/performance runs remain open. |
| 7. Functional suite | Not started | No `tests/functional/cases.yaml` or functional runner. |
| 8. Deployment preparation | Partial | Production compose and provider config prepared; smoke script now performs registration, ingestion, one viva answer, and project cleanup when given a small public Python repository. Public deployment and smoke execution still need credentials and a deployment environment. |
| 9. Repository facts | Partial | A4 plan, scope changes, eval design, inventory and deployment docs added. Architecture/walkthrough updated; `docs/openapi.json` generated from the current FastAPI app schema. Fetch it from the deployed API after deployment. |

## Validation from this pass

- Python 3.11.18 installed in `/tmp`; pinned backend lock installs after changing `networkx` to 3.6.1, `numpy` to 2.4.6, and removing its unnecessary `-e .` self-install entry.
- Ruff check/format, Python compileall, fresh SQLite schema initialization, Compose config validation, smoke-script CLI, and `git diff --check` pass.
- Focused F7, review queue, fallback, needs-review, Fernet encryption, and Git clone secret-redaction tests pass. Python 3.11 frontend/backend non-HTTP checks pass (34 broad tests earlier; 19 focused in the latest token/fallback pass).
- TestClient-backed API cases still hang in this host, including `/health`; a faulthandler trace showed the stall inside Starlette's in-process request transport. A full API suite result is not claimed.
- Frontend production build, ESLint, and TypeScript checks pass on Node 20.20.2.
- Frontend: `npm ci`, `npm run build`, `npm run lint` (`eslint .`), and `npx tsc --noEmit` passed. Next.js was updated to 15.5.29 and a PostCSS override added; npm install reported zero vulnerabilities.
- Docker image builds: unavailable because Docker daemon access is denied.
- Full-history secret scan: not run locally because Gitleaks is absent; CI action and hook are configured.

## Results caution

`docs/RESULTS.md` contains only script-produced values, many of which are explicitly smoke runs or awaiting labels. In particular: retrieval has four fixture queries, question candidates lack human ratings and show a high fallback rate, the model comparison failed with HTTP 429, injection has one case, performance has one session, and failure causes are unlabeled. Do not describe these as completed benchmark results.

## Next steps

1. Resolve the host's in-process ASGI test stall or run the complete API suite in CI; verify auth and isolation there.
2. Implement missing P1 explain/mutation, mock viva/question bank/progress/revision plan/version comparison features and functional cases.
3. Build/start Compose, run the full checks, and resolve all failures.
4. Have two independent raters complete the blind rating sheets, obtain supervisor decisions, then run required held-out evaluations and at least 200 production-like requests.
5. Deploy with human credentials, fetch `docs/openapi.json`, and run the authenticated public smoke flow.
