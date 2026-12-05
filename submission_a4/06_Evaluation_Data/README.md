# VivaPrep Evaluation Data & Results

All raw evaluation datasets and machine-generated outputs live in the repository under:
- `eval/datasets/` — `retrieval_test.jsonl`, `question_rating_sheet.csv`, `answer_rating_sheet.csv`, `followup_rating_sheet.csv`, `injection_cases.jsonl`, `dev/retrieval_dev.jsonl`
- `eval/results/` — `functional.json`, `retrieval_dev_summary.json`, `retrieval_summary.json`, `question_quality_summary.json`, `scoring_summary.json`, `agreement_summary.json`, `followup_summary.json`, `injection_summary.json`, `perf_summary.json`, `failures_summary.json`, `failures.csv`, `model_comparison_summary.json`
- `eval/scripts/` — deterministic evaluation & aggregation scripts (`make_results_md.py`, `run_functional.py`, etc.)

**Important:** Scripts never fabricate metrics. Any missing human rating or unrun benchmark outputs `AWAITING_HUMAN_LABELS` or `NOT COMPUTED`.

