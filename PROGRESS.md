# VivaPrep Assignment 4 Progress

Read `AGENTS.md`, then continue with the first unfinished item below.

## Status

This build pass prepared deployment, security scanning, bounded input handling, model call observability, and an initial deterministic report/code claim checker. Registration/login, signed bearer-token authentication, project/session ownership checks, deletion, and a first isolation test suite are now implemented. Assignment 4 is **not complete**: the full backend API suite, live deployment smoke flow, and remaining project requirements are still open.

| Phase | Status | Evidence / remaining gate |
|---|---|---|
| 0. Assignment 3 gaps | Partial | Fixed Compose's call to nonexistent Alembic config. Compose config passes. Frontend build, ESLint, and TypeScript checks pass using temporary Node 20.20.2. 28 backend tests passed; five TestClient-based tests hang with this host's Python 3.14 runtime (CI targets Python 3.11). Docker daemon is inaccessible. |
| 1. Hardening/engineering | Partial | CORS allow-list, report bounds/type checks, GitHub URL restriction in production, model timeouts, trace/session fields, observability API/page, multi-stage non-root images, CI gitleaks action, GHCR publishing, signed bearer auth, ownership checks, and project deletion added. Auth API tests are written but TestClient hangs on host Python 3.14; rerun on Python 3.11. Encrypted token storage, review queue, complete fallback, frontend tests, provider deploy command, and full-history secret scan remain open. |
| 2. Core product/F7 | Partial | Deterministic typed claim checks and endpoint added, with planted-conflict unit tests. LLM claim extraction, persisted conflict results, UI display, and excluding contradicted claims from question generation remain open. Difficulty/focus already exists. |
| 3. Explain/mutation | Not started | Explain mode, mutation operators, deterministic mutation answer key, browser flows and tests. |
| 4. Mock viva/question bank/progress/plan/versions | Not started | All listed feature flows and API/UI tests. |
| 5. JavaScript/TypeScript | Deferred proposal | No implementation or JS/TS benchmark. Supervisor agreement required before treating it as dropped. |
| 6. Scaled evaluation | Partial | Harness and candidate artifacts exist; run metadata stamping added to common output helpers. Current dataset is fixture smoke scale; human labels, multi-repo data, alternatives and required robustness/performance runs remain open. |
| 7. Functional suite | Not started | No `tests/functional/cases.yaml` or functional runner. |
| 8. Deployment preparation | Partial | Production compose and provider config prepared. Public deployment and authenticated smoke still need credentials and a deployment environment. |
| 9. Repository facts | Partial | A4 plan, scope changes, eval design, inventory and deployment docs added. Architecture/walkthrough updated for auth; `docs/openapi.json` must be fetched from a running API. |

## Validation from this pass

- `python3 -m compileall -q backend/app backend/tests scripts`: passed.
- `python3 scripts/smoke_deployed.py --help`: passed.
- `docker compose config -q`: passed.
- `git diff --check`: passed.
- `python3 -m pytest backend/tests -q`: could not collect; `ModuleNotFoundError: fastapi`.
- Ruff check/format on the backend: passed after mechanically fixing pre-existing import-order violations.
- Auth implementation: Ruff, format check, and Python compileall pass. Auth/password/JWT and API isolation tests are present; full API execution hangs under this host's Python 3.14 TestClient runtime and must be rerun with CI's Python 3.11.
- `python3 -m pytest backend/tests -q`: not completed because Starlette `TestClient` hangs on the host's Python 3.14 runtime; a non-TestClient subset passed (28 passed, 5 deselected).
- Frontend: `npm ci`, `npm run build`, `npm run lint` (`eslint .`), and `npx tsc --noEmit` passed. Next.js was updated to 15.5.29 and a PostCSS override added; npm install reported zero vulnerabilities.
- Docker image builds: unavailable because Docker daemon access is denied.
- Full-history secret scan: not run locally because Gitleaks is absent; CI action and hook are configured.

## Results caution

`docs/RESULTS.md` contains only script-produced values, many of which are explicitly smoke runs or awaiting labels. In particular: retrieval has four fixture queries, question candidates lack human ratings and show a high fallback rate, the model comparison failed with HTTP 429, injection has one case, performance has one session, and failure causes are unlabeled. Do not describe these as completed benchmark results.

## Next steps

1. Run the full backend suite and authenticated API smoke on Python 3.11; verify the new auth flow and ownership isolation.
2. Finish F7: extract claims with the configured LLM, persist verified results, show conflicts in the browser, and prove question generation filters contradicted claims.
3. Add review queue and reviewer UI; finish robust model fallback and expose actionable errors.
4. Implement missing P1 mock viva/question bank/progress/revision plan/version comparison features and functional cases.
5. Build/start Compose, run the full checks, and resolve all failures.
6. Have two independent raters complete the blind rating sheets, obtain supervisor decisions, then run required held-out evaluations and at least 200 production-like requests.
7. Deploy with human credentials, fetch `docs/openapi.json`, and run the authenticated public smoke flow.
