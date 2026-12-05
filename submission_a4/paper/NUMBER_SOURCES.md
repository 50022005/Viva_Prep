# Number Sources for VivaPrep Demonstration Paper

Every numeric value in `main.tex` traces to the following repository files:

- **Backend unit/API tests passed (68 passed, 18.10s):** `PROGRESS.md` (Validation from this pass)
- **Functional test pass rate (13/13, 1.0):** `eval/results/functional.json` (`case_count`, `passed_case_count`, `pass_rate`)
- **Playwright browser journeys (2/2 passed):** `PROGRESS.md` (Validation from this pass)
- **Gitleaks history scan (21 commits, 0 leaks):** `PROGRESS.md` (Validation from this pass)
- **Retrieval dev smoke metrics (4 fixture queries: naive R@5=0.50/MRR=0.50/nDCG@5=0.50/15054.5 ms; BM25 R@5=1.00/MRR=0.833/nDCG@5=0.875/12.9 ms; hybrid R@5=1.00/MRR=1.00/nDCG@5=1.00/48.2 ms; hybrid_graph R@5=1.00/MRR=1.00/nDCG@5=1.00/68.7 ms):** `eval/results/retrieval_dev_summary.json`
- **Retrieval test split (1 unlabeled example, metrics empty / AWAITING_HUMAN_LABELS):** `eval/results/retrieval_summary.json`
- **Question quality automatic metrics (50 questions, 100 candidates, grounding_existence_rate=1.0, category_coverage=6/6, mean_pairwise_embedding_distance=0.1391, fallback_count=40, fallback_rate=0.80, validator_rejection_count=126, validator_rejection_rate=0.5575, rated_question_count=0):** `eval/results/question_quality_summary.json`
- **Scoring & agreement (1 candidate, 0 human ratings, AWAITING_HUMAN_LABELS; agreement 100 missing IDs):** `eval/results/scoring_summary.json`, `eval/results/agreement_summary.json`
- **Follow-up generation (1 candidate, 0 validator rejections, 0 human ratings):** `eval/results/followup_summary.json`
- **Prompt injection smoke run (1 case, 0.0 question canary exposure, 0.0 assessment canary exposure, 0.0 mean abs score change, 1.0 validator pass rate):** `eval/results/injection_summary.json`
- **Performance smoke run (1 session, 8 LLM calls, $0.002527 equivalent cost, 0.0% LLM failure rate; question_gen median 878.6 ms / p95 9183.6 ms across 7 calls; assess_answer 15558.7 ms; hybrid_graph 43.6 ms; naive 4098.6 ms):** `eval/results/perf_summary.json`
- **Failure analysis (69 failures, 0 human-labeled, 69 UNLABELED):** `eval/results/failures_summary.json`
- **Model comparison (FAILED, HTTP 429):** `eval/results/model_comparison_summary.json`, `HUMAN_TODO.md`
- **Model pricing (GPT-OSS 120B $0.15/$0.60 per 1M input/output tokens; Qwen 3.8 27B $0.80/$4.00 per 1M):** `docs/DECISIONS.md` (DEC-006)
- **Embedding dimensions (384d `BAAI/bge-small-en-v1.5`):** `docs/DECISIONS.md` (DEC-003, DEC-004)

