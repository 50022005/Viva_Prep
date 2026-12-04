# Assignment 4 Build Plan

## Repository baseline

Assignment 3 delivered a Python-only repository ingestion pipeline, four retrieval strategies, adaptive viva sessions, a Next.js client, and evaluation scripts. Current checked-in results are mostly fixture smoke runs. The four-query retrieval fixture gives hybrid and hybrid-graph a perfect MRR/Recall@5, with hybrid faster; this is too small to justify a production switch. Question generation has 50 generated candidates but a 0.8 fallback rate and 126 validator rejections, so question quality and provider reliability need investigation. The 68 recorded failures have no human causes. Scoring, agreement, and test retrieval metrics are awaiting labels. The comparison run failed with HTTP 429.

## First remaining work

1. Re-run baseline tests in an environment with pinned dependencies; this checkout currently has no FastAPI installation and Docker availability is unverified.
2. Close the high-risk deployment gaps: authentication/ownership, project deletion, bounded uploads, CORS allow-list, timeouts, observability dimensions, production containers, CI secret scanning, and deploy instructions.
3. Add report/code conflict detection with deterministic checks and a planted-conflict fixture; prevent contradicted claims from entering question generation.
4. Keep the existing retrieval default until the held-out multi-repository test set supports a winner. Do not interpret fixture smoke results as benchmark evidence.
5. Expand explain/mutation, mock viva, question bank, progress and version comparison only after core ownership and reliability are closed.
6. Add JavaScript/TypeScript parsing only if capacity permits; otherwise record deferral with evidence.
7. Prepare the rating and performance pipelines, then have two independent people label the sheets. Never generate or infer human labels.
8. Prepare deployment configuration and smoke tooling; deployment itself requires team credentials and a public URL.

## Gates

Each phase requires its automated suite and relevant smoke checks. Human-only gates (independent ratings, supervisor agreement, member commits, credentials and public deployment) remain open until actually performed. Detailed status is maintained in `PROGRESS.md` and `HUMAN_TODO.md`.
