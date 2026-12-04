# Assignment 4 Build Plan

## Repository baseline

The A4 implementation now includes authenticated user isolation and deletion, fallback/review flows, deterministic report/code claim checks, explain and mutation modes, timed mock vivas, question-bank/progress/revision features, version re-indexing/comparison, and a manifest-backed functional runner. Current local verification: 68 backend tests passed, all 13 functional cases passed, and both Playwright journeys passed against the production Compose frontend. Production Compose images build and all services become healthy; `/health`, the frontend, and authenticated/unauthenticated observability checks passed. Gitleaks scanned 21 commits without finding leaks. These local gates do not establish remote CI success or public deployment.

The checked-in AI results remain smoke-scale, not final evaluation evidence. Retrieval has four fixture queries; question generation shows a 0.8 fallback rate and 126 validator rejections; 68 failures have no human causes; human scoring/agreement labels are missing; injection has one case; the model comparison failed with HTTP 429; and performance covers one session. Do not select or claim a benchmark winner from these results.

## First remaining work

1. Obtain the original proposal acceptance criteria and supervisor feedback; map all criteria. Obtain supervisor agreement for JS/TS support or a documented deferral.
2. Verify the complete GitHub Actions workflow on the project branch; local checks and workflow configuration do not establish remote CI success. Expand planted-conflict fixtures and integration coverage beyond the current deterministic fixture tests.
3. Expand and pin held-out evaluation data, collect independent human labels, compare alternatives, analyze errors, run prompt-injection/robustness tests, and measure 200 production-like requests. Keep defaults unchanged until results support a change.
4. Deploy with team credentials, fetch the live OpenAPI schema, and run the authenticated public smoke test.
5. Finalize repository facts and human obligations only from verified deployed code and results.

## Gates

Each phase requires its automated suite and relevant smoke checks. Human-only gates (independent ratings, supervisor agreement, member commits, credentials and public deployment) remain open until actually performed. Detailed status is maintained in `PROGRESS.md` and `HUMAN_TODO.md`.
