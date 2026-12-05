# VivaPrep AI Card

Verified against `docs/AI_INVENTORY.md`, `backend/app/config.py`, and `eval/results/` at commit `fe4c5be`.

| Component | Model / Version | Prompt | Purpose & Data | Evaluation Source | Safeguards & Limits |
|---|---|---|---|---|---|
| Question Generation | `openai/gpt-oss-120b` (fallback `qwen/qwen3.8-27b`) | `question_gen.v2` | Proposes viva questions & key points from indexed code/report units | `eval/results/question_quality_summary.json` (50 Qs; 1.0 grounding; 0.80 fallback; 0/100 rated) | Read-only tools, span validator, small-model + deterministic template fallback |
| Answer Assessment | `openai/gpt-oss-120b` | `assess.v2` | Marks key points & drafts feedback from question, evidence, answer | `eval/results/scoring_summary.json` (1 candidate; `AWAITING_HUMAN_LABELS`) | Verbatim quote check; deterministic score & outcome; `needs_review` flag |
| Follow-Up Generation | `openai/gpt-oss-120b` | `followup_gen.v2` | Drafts adaptive follow-ups on partial answers | `eval/results/followup_summary.json` (1 candidate; 0/1 rated) | Deterministic policy controls turn transitions |
| Report Claim Extraction | `openai/gpt-oss-120b` | `report_claim_extraction.v1` | Extracts typed file, symbol, dependency, endpoint claims from PDF | `eval/results/injection_summary.json` (1 smoke case, 0.0 leak) | Delimited untrusted input; schema check; deterministic checkout verification |
| Revision Plan Explanation | `openai/gpt-oss-120b` | `revision_plan.v1` | Explains prioritized revision items | `eval/results/functional.json` (`question-bank-progress-and-revision-plan`) | Cited unit IDs validated against index; deterministic fallback |
| Dense Embeddings | `BAAI/bge-small-en-v1.5` (384d) | N/A | Semantic code/report retrieval via `fastembed` | `eval/results/retrieval_dev_summary.json` (4 fixture queries) | Local CPU ONNX execution; $0 API cost; test split awaiting labels |

