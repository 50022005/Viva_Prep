# VivaPrep — Product Requirements Document (PRD)

**Track:** Pure Product | **Commit:** `fe4c5be` | **Status:** Assignment 4 Build

## 1. Problem Statement
University software engineering and AI courses use live oral defenses (vivas) to verify implementation understanding. Students struggle to connect report claims with cross-file code execution, while generic LLM tutors hallucinate symbols and cannot enforce deterministic grading or session rules.

## 2. Personas & Users
- **Student:** Prepares for an oral defense using their pinned Python GitHub repo and optional PDF report.
- **Instructor / TA:** Reviews flagged feedback, monitors LLM cost/latency, and uses viva reports to structure assessments.

## 3. Goals & Non-Goals
- **Goals:** Evidence-grounded viva Q&A, deterministic scoring/policy, report-vs-code conflict detection, explain & mutation practice, timed mock vivas, version comparison, and full LLM observability.
- **Non-Goals:** Authorship/plagiarism detection (explicitly out of scope); multi-language JS/TS parsing (proposed for deferral pending supervisor confirmation).

## 4. Feature List & Acceptance Criteria Traceability

| Feature ID | Feature | Priority | Status | Acceptance Criterion ID | Verified Test Case (`eval/results/functional.json`) |
|---|---|---|---|---|---|
| F1 | Service Health & DB Readiness | P0 | Complete | AC-F1 | `health-check` (**PASS**) |
| F2 | Auth & Owner Data Isolation | P0 | Complete | AC-F2a, AC-F2b | `account-authentication`, `user-data-isolation-and-deletion` (**PASS**) |
| F3 | Bounded Repo & PDF Validation | P0 | Complete | AC-F3 | `invalid-and-oversized-inputs` (**PASS**) |
| F4 | Pinned Repo & PDF Ingestion | P0 | Complete | AC-F4 | `project-ingestion` (**PASS**) |
| F5 | Adaptive Viva & Browser UI | P0 | Complete | AC-F5 | `browser-ui-journey` (**PASS**) |
| F6 | Feedback Flagging & Review Queue | P1 | Complete | AC-F6 | `feedback-review` (**PASS**) |
| F7 | Report-vs-Code Claim Verification | P1 | Complete | AC-F7 | `report-code-conflicts` (**PASS**) |
| F8 | Explain-This-Function Mode | P1 | Complete | AC-F8 | `explain-function-mode` (**PASS**) |
| F9 | In-Memory Mutation Debugging | P1 | Complete | AC-F9 | `mutation-debugging` (**PASS**) |
| F10 | Question Bank, Progress & Revision Plan | P1 | Complete | AC-F10 | `question-bank-progress-and-revision-plan` (**PASS**) |
| F11 | Server-Enforced Timed Mock Viva | P1 | Complete | AC-F11 | `timed-mock-viva` (**PASS**) |
| F12 | Project Versioning & Comparison | P2 | Complete | AC-F12 | `version-comparison` (**PASS**) |
| X1 | JS/TS Parsing & Benchmark | P2 | Proposed Deferral | AC-X1 | `[TODO: Attach supervisor decision]` |

*(Note: Original proposal F/X IDs should be cross-checked once proposal text is placed in `submission_a4/inputs/`.)*

## 5. Non-Functional Requirements (NFRs)
- **Security & Privacy:** Salted password hashes, signed bearer JWTs, Fernet-encrypted GitHub tokens, owner-scoped queries, delimited untrusted repo/student inputs, 0 secrets in git history (Gitleaks).
- **Performance & Cost:** Hybrid+Graph retrieval < 100 ms on fixture (`43.6 ms` measured); smoke session cost `$0.002527` USD.
- **Reliability:** Question generation falls back from primary LLM -> smaller LLM -> deterministic evidence template.

## 6. Risks & Open Issues
- Missing two-rater blind human labels (`eval/results/*summary.json`).
- Groq HTTP 429 rate-limit observed on `qwen/qwen3.8-27b` comparison run.
- Public cloud deployment and live `openapi.json` export remain open.

