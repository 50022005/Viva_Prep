# VivaPrep Evaluation Harness

All evaluation data is JSONL or CSV. Scripts read from `eval/datasets/` and write machine-readable
JSON summaries to `eval/results/`. No script may substitute fabricated metrics.

## Commands

```bash
python eval/scripts/run_retrieval_eval.py
python eval/scripts/run_scoring_eval.py
python eval/scripts/run_injection_eval.py
python eval/scripts/run_perf.py
python eval/scripts/make_results_md.py
```

## Missing Human Labels

- `retrieval_test.jsonl` must contain human-verified `evidence_unit_ids`.
- `answer_rating_sheet.csv` must contain rater 1 and rater 2 outcome columns.
- `question_rating_sheet.csv` must contain both raters' scores.
- `followup_rating_sheet.csv` must contain both raters' scores.

The scoring script exits non-zero when required labels are missing. Summary pages use
`NOT COMPUTED` or `AWAITING HUMAN LABELS` until files are created by real runs.
