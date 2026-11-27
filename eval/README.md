# VivaPrep Evaluation Harness

Evaluation runs use an isolated SQLite database at `eval/results/evaluation.db`; they do not
modify the application's configured database. Generated files and summaries are written under
`eval/results/`. Summary metrics are produced by scripts, never manually estimated.

## Setup and Smoke Runs

The ignored root `.env` must contain a valid `GROQ_API_KEY`. The configured models are
`openai/gpt-oss-120b` for primary runs and `qwen/qwen3.8-27b` for comparisons. Check Groq quota
before large runs; rate limits can stop a run.

```powershell
python eval/scripts/ingest_all.py --fixture
python eval/scripts/run_retrieval_eval.py --split dev
python eval/scripts/run_question_eval.py --limit 1 --project fixture
python eval/scripts/generate_answer_candidates.py --limit 1
python eval/scripts/run_followup_eval.py --limit 1
python eval/scripts/run_injection_eval.py --limit 1
python eval/scripts/run_perf.py --runs 1 --project fixture
```

The four-query fixture retrieval split is a development smoke test, not a held-out test result.
Question, answer, and follow-up output files are rating candidates, not human-quality findings.

## Full Runs

Add reviewed public repositories and full commit SHAs to `eval/repos.txt`, then ingest them:

```powershell
python eval/scripts/ingest_all.py
python eval/scripts/run_retrieval_eval.py --split test
python eval/scripts/run_question_eval.py --limit 50 --project <indexed-project>
python eval/scripts/generate_answer_candidates.py --limit 50
python eval/scripts/run_followup_eval.py --limit 50
python eval/scripts/run_injection_eval.py --limit 20
python eval/scripts/run_perf.py --runs 5 --project <indexed-project>
python eval/scripts/compare_models.py --limit 10 --project <indexed-project>
```

For question evaluation, `--limit` is the number of production/baseline pairs. For example,
`--limit 50` generates 100 candidate rows; use `--limit 25` for 50 rows total (25 per mode).

Large live runs make multiple model requests. Run them only after checking account quotas; a 429
response is recorded as a failed evaluation, not a successful result.

## Human Labels and Scoring

- Review `eval/datasets/retrieval_test.jsonl`, verify each query against the indexed repository, and
  populate `evidence_unit_ids` with the relevant unit IDs before running the test retrieval split.
- Two raters independently fill correctness, grounding, and difficulty columns in
  `eval/datasets/question_rating_sheet.csv`.
- Two raters independently fill outcome, 1–5 score, and per-key-point marks in
  `eval/datasets/answer_rating_sheet.csv`. Marks must identify every rubric key point with one of
  `covered`, `partial`, `missing`, or `contradicted`.
- Two raters independently fill relevance and progression columns in
  `eval/datasets/followup_rating_sheet.csv`.

AI-generated review suggestions are kept separately in
`eval/datasets/ai_rating_suggestions.jsonl` and
`eval/datasets/retrieval_label_suggestions.jsonl`; provisional failure-category and fix suggestions
for the current failure records are in `eval/datasets/ai_failure_suggestions.jsonl`. These are not
human labels and must not be copied into the rater columns or treated as ground truth until the team
reviews and adopts them. Rating suggestions cover only the candidates currently present, and the
current smoke data does not meet the 50-example targets.

Then compute the labeled results:

```powershell
python eval/scripts/run_question_eval.py --score-only
python eval/scripts/run_scoring_eval.py --limit 50
python eval/scripts/run_followup_eval.py --score-only
python eval/scripts/agreement.py --sheet eval/datasets/question_rating_sheet.csv --left rater1_correctness --right rater2_correctness --ordinal --labels 1,2,3,4,5
python eval/scripts/error_analysis.py
python eval/scripts/make_results_md.py
```

Incomplete labels produce `AWAITING_HUMAN_LABELS`/`NOT COMPUTED`; the scripts do not fill missing
ratings. `eval/results/failures.csv` intentionally leaves root causes and fixes blank for human
review.

The backend results endpoint and frontend results page read the generated summary files. Docker
Compose mounts `eval/results/` into the backend so the same summaries are visible in containers.
