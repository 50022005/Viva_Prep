# AI Inventory

| Component | Model/version | Prompt version | Purpose and data | Evaluation | Safeguards and limits |
|---|---|---|---|---|---|
| Viva question generation | `LLM_MODEL` (default `openai/gpt-oss-120b`), then `LLM_MODEL_SMALL` | question_gen.v2 | Proposes questions from indexed code/report evidence | `eval/results/question_quality_summary.json` | Read-only tools, evidence validators, primary retries, smaller-model fallback, deterministic template fallback; human ratings pending |
| Answer assessment | `LLM_MODEL` | assess.v2 | Proposes key-point marks and feedback from question, evidence and answer | `eval/results/scoring_summary.json` | Quote verification and deterministic score/outcome; human labels pending |
| Follow-up generation | `LLM_MODEL` | followup_gen.v2 | Writes adaptive follow-up using prior turn and evidence | `eval/results/followup_summary.json` | Policy transitions deterministic; candidate ratings pending |
| Report claim extraction | `LLM_MODEL` | report_claim_extraction.v1 | Extracts typed file, symbol, dependency, and endpoint claims from report chunks | `eval/results/injection_summary.json` (safety only; dedicated quality labels not yet collected) | Delimited untrusted report input; schema validation; deterministic verification against pinned checkout; unsupported claim kinds are discarded |
| Embeddings | `EMBEDDING_MODEL` (default `BAAI/bge-small-en-v1.5`) | N/A | Dense retrieval over code units and report chunks | `eval/results/retrieval_dev_summary.json` | Retrieval alternatives available; only four fixture queries currently measured |
| Evaluation alternatives | `LLM_MODEL`, `LLM_MODEL_SMALL` | component prompts | Compare model behavior and cost | `eval/results/model_comparison_summary.json` | Last run failed with HTTP 429; no winner is claimed |

Models and prompts are configurable; the table records defaults in this checkout. Evaluation results must be regenerated when defaults change.
