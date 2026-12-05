# Evaluation Data

This folder contains the non-secret datasets and result JSON files used in the submission slides. Dataset files are copied from `eval/datasets/`; result files are copied from `eval/results/` at build time. `llm_call_cost_summary.json` is a privacy-minimized aggregate recomputed from `eval/results/evaluation.db` (`llm_call` table); prompts, answers, API keys, and raw error text are not exported by that summary.

## Provenance and caveats

- `retrieval_dev.jsonl` and `retrieval_dev_summary.json` are a four-query fixture development smoke test, not a held-out benchmark.
- `retrieval_test.jsonl` currently contains one unlabeled fixture example; `retrieval_summary.json` is `AWAITING_HUMAN_LABELS`.
- Rating CSVs contain `rater1`/`rater2` values, but rater identities and independence are not documented. The computed agreement values describe those columns only until the team verifies provenance.
- `injection_cases.jsonl` contains the test suite, while the current result JSON records only one evaluated case.
- `failures.csv` is the packaged review worksheet snapshot; edit the canonical `eval/results/failures.csv`. For unresolved rows, check evidence/source and correct `cause`, `evidence`, or `fix`; keep `needs_investigation` until the evidence supports confirmation. The summary accepts `confirmed` or `human-verified` as confirmed statuses.
- Current failure status: 71 human-confirmed and 7 pending. After edits, run `python eval/scripts/error_analysis.py` to refresh the summary; it preserves review fields by ID.
- Cost fields are configured-price equivalents, not a provider invoice.
- These files contain fixture or generated evaluation content; review for privacy and confirm the rater provenance before external distribution.

## Files
- `agreement_summary.json`
- `answer_rating_sheet.csv`
- `failures.csv`
- `failures_summary.json`
- `followup_rating_sheet.csv`
- `followup_summary.json`
- `injection_case_results.json`
- `injection_cases.jsonl`
- `injection_summary.json`
- `llm_call_cost_summary.json`
- `model_comparison_summary.json`
- `perf_summary.json`
- `question_quality_summary.json`
- `question_rating_sheet.csv`
- `retrieval_dev.jsonl`
- `retrieval_dev_summary.json`
- `retrieval_summary.json`
- `retrieval_test.jsonl`
- `scoring_summary.json`
