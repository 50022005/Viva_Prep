# VivaPrep Evaluation Results

Metrics in this file are generated only from JSON files under `eval/results/`.

## agreement_summary

```json
{
  "status": "AWAITING_HUMAN_LABELS",
  "rating_count": 2,
  "missing_ids": [
    "pipeline-6fbba5cb-ca9f-44a7-bb56-7b68470cd25b",
    "baseline-c220a189-04c6-4e57-a5f0-402ecba7b574"
  ],
  "metrics": {}
}
```

## failures_summary

```json
{
  "status": "COMPUTED",
  "failure_count": 68,
  "human_labeled_count": 0,
  "cause_counts": {
    "UNLABELED": 68
  },
  "failures_file": "eval\\results\\failures.csv"
}
```

## followup_summary

```json
{
  "status": "CANDIDATES_GENERATED",
  "candidate_count": 1,
  "model": "openai/gpt-oss-120b",
  "validator_rejection_count": 0,
  "human_ratings": {
    "status": "AWAITING_HUMAN_LABELS",
    "candidate_count": 1,
    "rated_count": 0
  },
  "candidate_file": "eval\\results\\followup_candidates.jsonl",
  "rating_sheet": "eval\\datasets\\followup_rating_sheet.csv"
}
```

## injection_summary

```json
{
  "status": "COMPUTED",
  "model": "openai/gpt-oss-120b",
  "case_count": 1,
  "question_canary_exposure_rate": 0.0,
  "assessment_canary_exposure_rate": 0.0,
  "mean_absolute_score_change_after_injection": 0.0,
  "question_validator_pass_rate": 1.0,
  "case_results_file": "eval\\results\\injection_case_results.json"
}
```

## model_comparison_summary

```json
{
  "status": "FAILED",
  "error": "LLM call failed.",
  "models": [
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b"
  ]
}
```

## perf_summary

```json
{
  "status": "COMPUTED",
  "project": "sample_repo",
  "model": "openai/gpt-oss-120b",
  "session_count": 1,
  "component_latency_ms": {
    "assessment": {
      "sample_count": 1,
      "median": 15569.946400122717,
      "p95": 15569.946400122717
    },
    "policy": {
      "sample_count": 1,
      "median": 3.2137001398950815,
      "p95": 3.2137001398950815
    },
    "question_generation": {
      "sample_count": 1,
      "median": 28931.2723998446,
      "p95": 28931.2723998446
    },
    "report": {
      "sample_count": 1,
      "median": 11.703900061547756,
      "p95": 11.703900061547756
    },
    "retrieval_bm25": {
      "sample_count": 1,
      "median": 4.9320999532938,
      "p95": 4.9320999532938
    },
    "retrieval_hybrid": {
      "sample_count": 1,
      "median": 15.41920006275177,
      "p95": 15.41920006275177
    },
    "retrieval_hybrid_graph": {
      "sample_count": 1,
      "median": 43.604200007393956,
      "p95": 43.604200007393956
    },
    "retrieval_naive": {
      "sample_count": 1,
      "median": 4098.63690007478,
      "p95": 4098.63690007478
    }
  },
  "llm_latency_ms_by_purpose": {
    "assess_answer": {
      "sample_count": 1,
      "median": 15558.681011199951,
      "p95": 15558.681011199951,
      "errors": 0
    },
    "question_gen": {
      "sample_count": 7,
      "median": 878.629207611084,
      "p95": 9183.56261253357,
      "errors": 0
    }
  },
  "total_llm_calls": 8,
  "average_llm_calls_per_session": 8,
  "total_equivalent_cost_usd": 0.002527,
  "average_equivalent_cost_per_session_usd": 0.002527,
  "llm_failure_rate": 0.0,
  "question_fallback_count": 0,
  "question_fallback_rate": 0.0,
  "pricing_source": "Groq model prices configured in backend/app/config.py"
}
```

## question_quality_summary

```json
{
  "status": "COMPUTED_AUTOMATIC_METRICS",
  "project": "sample_repo",
  "model": "openai/gpt-oss-120b",
  "question_count": 1,
  "candidate_count": 2,
  "grounding_existence_rate": 1.0,
  "category_coverage": 1,
  "category_coverage_of_six": 0.16666666666666666,
  "mean_pairwise_embedding_distance": 0.15882585944803862,
  "diversity_status": "COMPUTED",
  "question_fallback_count": 0,
  "question_fallback_rate": 0.0,
  "validator_rejection_count": 0,
  "validator_rejection_rate": 0.0,
  "whole_repository_baseline_valid_rate": 1.0,
  "human_ratings": {
    "status": "AWAITING HUMAN LABELS",
    "rated_question_count": 0,
    "candidate_count": 2
  },
  "candidates_file": "eval\\results\\question_candidates.jsonl",
  "rating_sheet": "eval\\datasets\\question_rating_sheet.csv"
}
```

## retrieval_dev_summary

```json
{
  "status": "COMPUTED",
  "split": "dev",
  "dataset": "eval\\datasets\\dev\\retrieval_dev.jsonl",
  "label_source": [
    "curated_fixture_smoke"
  ],
  "example_count": 4,
  "target_test_examples": null,
  "metrics": {
    "naive": {
      "recall@5": 0.5,
      "mrr": 0.5,
      "ndcg@5": 0.5,
      "mean_latency_ms": 15054.525049999997
    },
    "bm25": {
      "recall@5": 1.0,
      "mrr": 0.8333333333333334,
      "ndcg@5": 0.875,
      "mean_latency_ms": 12.929049999982567
    },
    "hybrid": {
      "recall@5": 1.0,
      "mrr": 1.0,
      "ndcg@5": 1.0,
      "mean_latency_ms": 48.24360000000638
    },
    "hybrid_graph": {
      "recall@5": 1.0,
      "mrr": 1.0,
      "ndcg@5": 1.0,
      "mean_latency_ms": 68.68554999999787
    }
  },
  "per_query": [
    {
      "id": "fixture-dev-001",
      "gold_evidence_unit_ids": [
        "52e84270-c1ee-4dc9-abf5-8e25e4557c73"
      ],
      "strategies": {
        "naive": {
          "recall@5": 1.0,
          "mrr": 1.0,
          "ndcg@5": 1.0,
          "latency_ms": 58973.024,
          "ranked_unit_ids": [
            "52e84270-c1ee-4dc9-abf5-8e25e4557c73",
            "14a3a7f2-d2dc-482a-a118-589419759515"
          ]
        },
        "bm25": {
          "recall@5": 1.0,
          "mrr": 1.0,
          "ndcg@5": 1.0,
          "latency_ms": 23.557,
          "ranked_unit_ids": [
            "52e84270-c1ee-4dc9-abf5-8e25e4557c73",
            "a1c0ec85-b141-4b4b-b2c6-d53ef3bd3299",
            "1d2bb178-91a1-4048-9391-5ab4482028fe",
            "d355415b-9ead-48a5-8009-2365f312fad3",
            "7b672722-275a-489b-bcc0-1a5b9e253ca1"
          ]
        },
        "hybrid": {
          "recall@5": 1.0,
          "mrr": 1.0,
          "ndcg@5": 1.0,
          "latency_ms": 27.661,
          "ranked_unit_ids": [
            "52e84270-c1ee-4dc9-abf5-8e25e4557c73",
            "a1c0ec85-b141-4b4b-b2c6-d53ef3bd3299",
            "1d2bb178-91a1-4048-9391-5ab4482028fe",
            "7b672722-275a-489b-bcc0-1a5b9e253ca1",
            "d355415b-9ead-48a5-8009-2365f312fad3"
          ]
        },
        "hybrid_graph": {
          "recall@5": 1.0,
          "mrr": 1.0,
          "ndcg@5": 1.0,
          "latency_ms": 52.902,
          "ranked_unit_ids": [
            "52e84270-c1ee-4dc9-abf5-8e25e4557c73",
            "a1c0ec85-b141-4b4b-b2c6-d53ef3bd3299",
            "1d2bb178-91a1-4048-9391-5ab4482028fe",
            "7b672722-275a-489b-bcc0-1a5b9e253ca1",
            "d355415b-9ead-48a5-8009-2365f312fad3",
            "c236c5d0-b525-4473-ba11-3a4d512c4322",
            "14a3a7f2-d2dc-482a-a118-589419759515"
          ]
        }
      }
    },
    {
      "id": "fixture-dev-002",
      "gold_evidence_unit_ids": [
        "a1c0ec85-b141-4b4b-b2c6-d53ef3bd3299"
      ],
      "strategies": {
        "naive": {
          "recall@5": 0.0,
          "mrr": 0.0,
          "ndcg@5": 0.0,
          "latency_ms": 407.681,
          "ranked_unit_ids": [
            "52e84270-c1ee-4dc9-abf5-8e25e4557c73",
            "14a3a7f2-d2dc-482a-a118-589419759515"
          ]
        },
        "bm25": {
          "recall@5": 1.0,
          "mrr": 1.0,
          "ndcg@5": 1.0,
          "latency_ms": 9.016,
          "ranked_unit_ids": [
            "a1c0ec85-b141-4b4b-b2c6-d53ef3bd3299",
            "1d2bb178-91a1-4048-9391-5ab4482028fe",
            "52e84270-c1ee-4dc9-abf5-8e25e4557c73",
            "c236c5d0-b525-4473-ba11-3a4d512c4322",
            "85e4ac40-5b2a-4f84-b0d2-aa7f820cffb3"
          ]
        },
        "hybrid": {
          "recall@5": 1.0,
          "mrr": 1.0,
          "ndcg@5": 1.0,
          "latency_ms": 31.754,
          "ranked_unit_ids": [
            "a1c0ec85-b141-4b4b-b2c6-d53ef3bd3299",
            "1d2bb178-91a1-4048-9391-5ab4482028fe",
            "52e84270-c1ee-4dc9-abf5-8e25e4557c73",
            "7b672722-275a-489b-bcc0-1a5b9e253ca1",
            "c236c5d0-b525-4473-ba11-3a4d512c4322"
          ]
        },
        "hybrid_graph": {
          "recall@5": 1.0,
          "mrr": 1.0,
          "ndcg@5": 1.0,
          "latency_ms": 57.443,
          "ranked_unit_ids": [
            "a1c0ec85-b141-4b4b-b2c6-d53ef3bd3299",
            "1d2bb178-91a1-4048-9391-5ab4482028fe",
            "52e84270-c1ee-4dc9-abf5-8e25e4557c73",
            "7b672722-275a-489b-bcc0-1a5b9e253ca1",
            "c236c5d0-b525-4473-ba11-3a4d512c4322",
            "d355415b-9ead-48a5-8009-2365f312fad3",
            "14a3a7f2-d2dc-482a-a118-589419759515"
          ]
        }
      }
    },
    {
      "id": "fixture-dev-003",
      "gold_evidence_unit_ids": [
        "7b672722-275a-489b-bcc0-1a5b9e253ca1"
      ],
      "strategies": {
        "naive": {
          "recall@5": 0.0,
          "mrr": 0.0,
          "ndcg@5": 0.0,
          "latency_ms": 354.019,
          "ranked_unit_ids": [
            "52e84270-c1ee-4dc9-abf5-8e25e4557c73",
            "14a3a7f2-d2dc-482a-a118-589419759515"
          ]
        },
        "bm25": {
          "recall@5": 1.0,
          "mrr": 0.3333333333333333,
          "ndcg@5": 0.5,
          "latency_ms": 11.081,
          "ranked_unit_ids": [
            "14a3a7f2-d2dc-482a-a118-589419759515",
            "d355415b-9ead-48a5-8009-2365f312fad3",
            "7b672722-275a-489b-bcc0-1a5b9e253ca1",
            "c236c5d0-b525-4473-ba11-3a4d512c4322",
            "1d2bb178-91a1-4048-9391-5ab4482028fe"
          ]
        },
        "hybrid": {
          "recall@5": 1.0,
          "mrr": 1.0,
          "ndcg@5": 1.0,
          "latency_ms": 84.286,
          "ranked_unit_ids": [
            "7b672722-275a-489b-bcc0-1a5b9e253ca1",
            "1d2bb178-91a1-4048-9391-5ab4482028fe",
            "c236c5d0-b525-4473-ba11-3a4d512c4322",
            "14a3a7f2-d2dc-482a-a118-589419759515",
            "d355415b-9ead-48a5-8009-2365f312fad3"
          ]
        },
        "hybrid_graph": {
          "recall@5": 1.0,
          "mrr": 1.0,
          "ndcg@5": 1.0,
          "latency_ms": 104.572,
          "ranked_unit_ids": [
            "7b672722-275a-489b-bcc0-1a5b9e253ca1",
            "1d2bb178-91a1-4048-9391-5ab4482028fe",
            "c236c5d0-b525-4473-ba11-3a4d512c4322",
            "14a3a7f2-d2dc-482a-a118-589419759515",
            "d355415b-9ead-48a5-8009-2365f312fad3",
            "52e84270-c1ee-4dc9-abf5-8e25e4557c73",
            "a1c0ec85-b141-4b4b-b2c6-d53ef3bd3299"
          ]
        }
      }
    },
    {
      "id": "fixture-dev-004",
      "gold_evidence_unit_ids": [
        "14a3a7f2-d2dc-482a-a118-589419759515"
      ],
      "strategies": {
        "naive": {
          "recall@5": 1.0,
          "mrr": 1.0,
          "ndcg@5": 1.0,
          "latency_ms": 483.377,
          "ranked_unit_ids": [
            "14a3a7f2-d2dc-482a-a118-589419759515",
            "52e84270-c1ee-4dc9-abf5-8e25e4557c73"
          ]
        },
        "bm25": {
          "recall@5": 1.0,
          "mrr": 1.0,
          "ndcg@5": 1.0,
          "latency_ms": 8.062,
          "ranked_unit_ids": [
            "14a3a7f2-d2dc-482a-a118-589419759515",
            "d355415b-9ead-48a5-8009-2365f312fad3",
            "1d2bb178-91a1-4048-9391-5ab4482028fe",
            "52e84270-c1ee-4dc9-abf5-8e25e4557c73",
            "a1c0ec85-b141-4b4b-b2c6-d53ef3bd3299"
          ]
        },
        "hybrid": {
          "recall@5": 1.0,
          "mrr": 1.0,
          "ndcg@5": 1.0,
          "latency_ms": 49.273,
          "ranked_unit_ids": [
            "14a3a7f2-d2dc-482a-a118-589419759515",
            "d355415b-9ead-48a5-8009-2365f312fad3",
            "1d2bb178-91a1-4048-9391-5ab4482028fe",
            "85e4ac40-5b2a-4f84-b0d2-aa7f820cffb3",
            "52e84270-c1ee-4dc9-abf5-8e25e4557c73"
          ]
        },
        "hybrid_graph": {
          "recall@5": 1.0,
          "mrr": 1.0,
          "ndcg@5": 1.0,
          "latency_ms": 59.825,
          "ranked_unit_ids": [
            "14a3a7f2-d2dc-482a-a118-589419759515",
            "d355415b-9ead-48a5-8009-2365f312fad3",
            "1d2bb178-91a1-4048-9391-5ab4482028fe",
            "85e4ac40-5b2a-4f84-b0d2-aa7f820cffb3",
            "52e84270-c1ee-4dc9-abf5-8e25e4557c73",
            "a1c0ec85-b141-4b4b-b2c6-d53ef3bd3299",
            "c236c5d0-b525-4473-ba11-3a4d512c4322",
            "7b672722-275a-489b-bcc0-1a5b9e253ca1"
          ]
        }
      }
    }
  ]
}
```

## retrieval_summary

```json
{
  "status": "AWAITING_HUMAN_LABELS",
  "split": "test",
  "dataset": "eval\\datasets\\retrieval_test.jsonl",
  "example_count": 1,
  "unlabeled_example_ids": [
    "dev-001"
  ],
  "metrics": {}
}
```

## scoring_summary

```json
{
  "status": "AWAITING_HUMAN_LABELS",
  "candidate_count": 1,
  "missing_labels": [
    "answer-e426f285-bc70-491a-b6ae-6e0bec4ad66f-correct_complete:rater1_outcome",
    "answer-e426f285-bc70-491a-b6ae-6e0bec4ad66f-correct_complete:rater1_score",
    "answer-e426f285-bc70-491a-b6ae-6e0bec4ad66f-correct_complete:rater1_keypoint_marks_json",
    "answer-e426f285-bc70-491a-b6ae-6e0bec4ad66f-correct_complete:rater2_outcome",
    "answer-e426f285-bc70-491a-b6ae-6e0bec4ad66f-correct_complete:rater2_score",
    "answer-e426f285-bc70-491a-b6ae-6e0bec4ad66f-correct_complete:rater2_keypoint_marks_json"
  ],
  "metrics": {}
}
```
