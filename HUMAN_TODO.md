# VivaPrep: Human Tasks & Responsibilities (AI-4009)

As mandated by Section 14 of the brief, the following tasks require human intervention, verification, and action:

## 1. Credentials & Configuration
- [x] Add `GROQ_API_KEY` to the ignored `.env`; a small live request verified it without exposing the key.
- [x] Configure the primary and comparison Groq model IDs in defaults and `.env.example`.
- [ ] (Optional) Provide `GITHUB_TOKEN` in `.env` to avoid public GitHub rate limits on large repos.
- [ ] Check Groq quota in the console (RPM, TPM, RPD) and update local limits to match your tier. The comparison model returned HTTP 429 for output-token throughput; keep large comparisons paused until its limits/reset window are confirmed.

## 2. Evaluation Labeling & Human Rating
- [ ] **Retrieval Evaluation (`eval/datasets/retrieval_test.jsonl`)**: Review/replace the draft query, verify relevant evidence IDs against the indexed repository, and label the required 50 held-out queries across reviewed pinned repositories.
- [ ] **Question Quality Rating (`eval/datasets/question_rating_sheet.csv`)**: Generate 50 questions, then have two raters independently score correctness, grounding, and difficulty appropriateness (1-5).
- [ ] **Answer Quality Rating (`eval/datasets/answer_rating_sheet.csv`)**: Generate 50 synthetic answer cases; two raters independently assign outcome, 1-5 score, and a mark for every key point before running `run_scoring_eval.py`.
- [ ] **Follow-Up Quality Rating (`eval/datasets/followup_rating_sheet.csv`)**: Generate 50 adaptive follow-ups; two raters independently score relevance and progression (1-5).
- [ ] **Failure Taxonomy (`eval/results/failures.csv`)**: Review system failures and assign categorized root causes (parsing, retrieval, question quality, classification, scoring, external service) with planned or applied fixes.
- [ ] Review and pin 6-8 appropriately licensed public repositories by full commit SHA in `eval/repos.txt` before treating cross-repository metrics as a test benchmark.

## 3. Team Member Commits & Code Understanding
- [ ] **Member 1 (Hashim)**: Review ingestion and retrieval code, run local tests, contribute commits (e.g., custom test cases, edge case handling in chunker or callgraph).
- [ ] **Member 2**: Review viva policy and scoring logic, run local sessions, contribute commits (e.g., prompt improvements, test assertions).
- [ ] Both members: Read `docs/WALKTHROUGH.md` and conduct a peer walkthrough to ensure full oral defense readiness.

## 4. Deployment
- [ ] Install/enable Docker, then run `docker compose up --build` and validate a real browser session; Docker is not installed in the current environment.
- [ ] Deploy backend + PostgreSQL (with pgvector) to Railway or VPS / Supabase.
- [ ] Deploy frontend to Vercel.
- [ ] Verify deployment environment variables and paste public live URL into `README.md`.

## 5. Course Submissions & Defense Prep
- [ ] Obtain supervisor approval email for scope and approach.
- [ ] Prepare viva defense slide deck based on `docs/RESULTS.md`.
- [ ] Update `docs/AI_TOOL_DECLARATION.md` with team contributions.
- [ ] Rehearse live demo script (`docs/DEMO_SCRIPT.md`).
