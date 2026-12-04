# VivaPrep: Human Tasks & Responsibilities (AI-4009)

As mandated by Section 14 of the brief, the following tasks require human intervention, verification, and action:

## 1. Credentials & Configuration
- [x] Add `GROQ_API_KEY` to the ignored `.env`; a small live request verified it without exposing the key.
- [x] Configure the primary and comparison Groq model IDs in defaults and `.env.example`.
- [ ] (Optional) Provide `GITHUB_TOKEN` in `.env` to avoid public GitHub rate limits on large repos.
- [ ] Set a strong `ADMIN_TOKEN` and exact production `CORS_ORIGINS` before exposing admin observability.
- [ ] Check Groq quota in the console (RPM, TPM, RPD) and update local limits to match your tier. The comparison model returned HTTP 429 for output-token throughput; keep large comparisons paused until its limits/reset window are confirmed.

## 2. Evaluation Labeling & Human Rating
- Current offline check: the question sheet has 100 candidate rows and 0 human ratings; answer and follow-up sheets each have 1 row and 0 ratings. Failure analysis reports 69 failures with 0 human causes. These are preparation counts, not evaluation results.
- [ ] **Retrieval Evaluation (`eval/datasets/retrieval_test.jsonl`)**: Review/replace the draft query, verify relevant evidence IDs against the indexed repository, and label the required 50 held-out queries across reviewed pinned repositories.
- [ ] **Question Quality Rating (`eval/datasets/question_rating_sheet.csv`)**: Generate at least 100 examples where feasible (otherwise at least 50 with a written justification); two raters independently score correctness, grounding, and difficulty appropriateness.
- [ ] **Answer Quality Rating (`eval/datasets/answer_rating_sheet.csv`)**: Prepare at least 100 cases where feasible (otherwise at least 50 with a written justification); include 30+ human-written answers and obtain two independent labels for outcome, score, and key-point marks before running `run_scoring_eval.py`.
- [ ] **Follow-Up Quality Rating (`eval/datasets/followup_rating_sheet.csv`)**: Generate at least 100 examples where feasible (otherwise at least 50 with a written justification); two raters score relevance and progression.
- [ ] **Failure Taxonomy (`eval/results/failures.csv`)**: Review system failures and assign categorized root causes (parsing, retrieval, question quality, classification, scoring, external service) with planned or applied fixes.
- [ ] Review and pin 6-8 appropriately licensed public repositories by full commit SHA in `eval/repos.txt` before treating cross-repository metrics as a test benchmark.
- [ ] Complete at least 100 examples/component where feasible (never below 50 with written justification); current sheets are not sufficient evidence of agreement.
- [ ] Label 30+ human-written answers and collect two independent raters' labels before running agreement/scoring metrics.
- [ ] Review at least 50 prompt-injection cases and 200 production-like requests at stated concurrency; current injection/performance outputs are smoke runs only.

## 3. Team Member Commits & Code Understanding
- [ ] **Member 1 (Hashim)**: Review ingestion and retrieval code, run local tests, contribute commits (e.g., custom test cases, edge case handling in chunker or callgraph).
- [ ] **Member 2**: Review viva policy and scoring logic, run local sessions, contribute commits (e.g., prompt improvements, test assertions).
- [ ] Both members: Read `docs/WALKTHROUGH.md` and conduct a peer walkthrough to ensure full oral defense readiness.

## 4. Deployment
- [x] Run `docker compose up --build` and validate the application in a real browser. Production images built, database/backend/frontend became healthy, `/health` reported a connected database, and the production browser journeys passed. Public provider deployment remains separate.
- [ ] Deploy backend + PostgreSQL (with pgvector) to Railway or VPS / Supabase.
- [ ] Deploy frontend to Vercel.
- [ ] Verify deployment environment variables and paste public live URL into `README.md`.
- [ ] For CI deployment, set GitHub secrets `RAILWAY_TOKEN`, `RAILWAY_SERVICE_ID`, `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`, plus repository variable `NEXT_PUBLIC_API_URL`.
- Deployment blocker check: none of those required secrets/variables is currently configured in the GitHub repository or local environment. Configure them in GitHub Settings after choosing/provisioning the provider targets; do not send secret values in chat.
- [x] Verify authentication, ownership isolation, and the complete backend API suite on Python 3.11 locally (68 tests passed).
- [ ] Verify authentication and ownership isolation again in the deployed smoke flow before public deployment.
- [ ] Run `python scripts/export_openapi.py https://<backend-host>` and commit the live API schema to `docs/openapi.json`.

## 5. Remaining engineering
- [x] Add registration/login, token validation, per-user project/session ownership, project deletion cascade, and cross-user denial tests. The Python 3.11 API tests pass locally.
- [x] Add encrypted per-user GitHub token storage, Contents-read-only setup instructions, and use tokens only for HTTPS clone requests. Configure and back up `GITHUB_TOKEN_ENCRYPTION_KEY` before enabling private repository access.
- [x] Implement F7 model claim extraction, saved conflict results, visible conflict UI, and contradicted-claim exclusion tests. Broader held-out evaluation remains open.
- [x] Add `review_queue`, student feedback flag action, and admin review page; add smaller-model then evidence-template question fallback and a visible needs-review state. Runtime/integration validation remains open.
- [x] Implement explain/mutation questions, mock viva, question bank, progress/revision plan/version comparison, and the manifest-backed API/browser functional runner. The functional suite passes 13/13 cases, including 2 production-Compose browser journeys; original proposal acceptance criteria are still unavailable.
- [ ] Obtain supervisor decision on JavaScript/TypeScript support or formal deferral.
- [x] Install Node 20.20.2 in `/tmp` and run the frontend production build, ESLint, and TypeScript check. These passed; Next.js was updated to 15.5.29 and the npm install reported zero vulnerabilities.
- [x] Build and start both production containers from Compose and rerun the local backend, functional, browser, frontend lint/type, and Ruff checks (68 backend tests and 13/13 functional cases passed).
- [x] Execute the Gitleaks full-history scan (21 commits scanned, no leaks found). Re-run after future commits if repository history changes.
- [ ] Verify the complete GitHub Actions workflow on the project branch; the latest remote run failed at Ruff on an older branch head. The current local full Ruff check passes, but the branch is 12 commits ahead of its remote and has additional uncommitted changes. Push only after review/authorization, then rerun CI.

## 6. Course Submissions & Defense Prep
- [ ] Obtain supervisor approval email for scope and approach.
- [ ] Prepare viva defense slide deck based on `docs/RESULTS.md`.
- [ ] Update `docs/AI_TOOL_DECLARATION.md` with team contributions.
- [ ] Rehearse live demo script (`docs/DEMO_SCRIPT.md`).
