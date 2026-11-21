# VivaPrep: Human Tasks & Responsibilities (AI-4009)

As mandated by Section 14 of the brief, the following tasks require human intervention, verification, and action:

## 1. Credentials & Configuration
- [ ] Provide `GROQ_API_KEY` in `.env` (copy from `.env.example`).
- [ ] (Optional) Provide `GITHUB_TOKEN` in `.env` to avoid public GitHub rate limits on large repos.
- [ ] Check rate limits in the Groq console (RPM, TPM, RPD) and update `GROQ_RPM_LIMIT` and `GROQ_CONCURRENCY` in `.env` to match your tier.

## 2. Evaluation Labeling & Human Rating
- [ ] **Retrieval Evaluation (`eval/datasets/retrieval_test.jsonl`)**: Verify LLM-drafted candidate queries in `retrieval_candidates.csv` and populate true positive `evidence_unit_ids`.
- [ ] **Question Quality Rating (`eval/datasets/question_rating_sheet.csv`)**: Two raters independently score 50 generated questions on Technical Correctness (1-5), Grounding (1-5), and Difficulty Appropriateness (1-5).
- [ ] **Answer Quality Rating (`eval/datasets/answer_rating_sheet.csv`)**: Two raters independently assign categorical labels (`correct_complete`, `incomplete`, `partially_correct`, `conceptual_misunderstanding`) and key-point coverage marks before running `run_scoring_eval.py`.
- [ ] **Follow-Up Quality Rating (`eval/datasets/followup_rating_sheet.csv`)**: Two raters score relevance and progression for 50 adaptive follow-ups.
- [ ] **Failure Taxonomy (`eval/results/failures.csv`)**: Review system failures and assign categorized root causes (parsing, retrieval, question quality, classification, scoring, external service) with planned or applied fixes.

## 3. Team Member Commits & Code Understanding
- [ ] **Member 1 (Hashim)**: Review ingestion and retrieval code, run local tests, contribute commits (e.g., custom test cases, edge case handling in chunker or callgraph).
- [ ] **Member 2**: Review viva policy and scoring logic, run local sessions, contribute commits (e.g., prompt improvements, test assertions).
- [ ] Both members: Read `docs/WALKTHROUGH.md` and conduct a peer walkthrough to ensure full oral defense readiness.

## 4. Deployment
- [ ] Deploy backend + PostgreSQL (with pgvector) to Railway or VPS / Supabase.
- [ ] Deploy frontend to Vercel.
- [ ] Verify deployment environment variables and paste public live URL into `README.md`.

## 5. Course Submissions & Defense Prep
- [ ] Obtain supervisor approval email for scope and approach.
- [ ] Prepare viva defense slide deck based on `docs/RESULTS.md`.
- [ ] Update `docs/AI_TOOL_DECLARATION.md` with team contributions.
- [ ] Rehearse live demo script (`docs/DEMO_SCRIPT.md`).
