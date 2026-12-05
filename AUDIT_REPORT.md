# VivaPrep Assignment 3 Completion Audit

## 1. Header

- Audit date: 2026-11-22
- Audited HEAD: `7d15148f1eda136c710be159be1945fabaf7c476`
- Branch: `feat/frontend`
- Environment: Windows; Python 3.13.5; Node 22.18.0; npm 10.9.3
- Docker: not installed / `docker --version` unavailable
- Real Groq key: configured in the ignored `.env` but Docker/live-browser verification was not performed
- Audit script results: `audit/logs/e2e.json`, `audit/logs/recompute.json`

## 2. Verdict

- **Overall readiness: Not ready**
- Three biggest risks:
  1. Docker startup is broken or unverifiable and migrations are not reproducible.
  2. Evaluation is not human-labelled; 50-example course metrics are absent.
  3. Taimoor Ahmad has no commit evidence, no public pull requests are present, and deployment is missing.
- Estimated implementation share: **NOT VERIFIABLE** because no proposal document or F1-F7/X1-X4 feature list exists. Based only on the visible core scope, roughly **70% of the implementation is present**, but the percentage is not an Assignment 3 proposal estimate.

## 3. Results table

| ID | Requirement | Status | Evidence | Wrong or missing | Fix | Effort |
|---|---|---|---|---|---|---|
| A1 | Docker fresh build | FAIL | `docker --version` returned command not found. | No Docker runtime exists here. | Install Docker, run compose, save logs. | M |
| A2 | Migrations and health | FAIL | No `alembic/` directory exists; compose runs `alembic upgrade head`; init_db creates tables with `create_all()` in `backend/app/db.py`. | Migration command does not match repository. | Add Alembic migrations or remove Alembic startup command. | M |
| A3 | README instructions | PARTIAL | Backend tests/build pass locally; Docker instructions cannot run. | README's compose path is unverifiable. | Fix Docker startup and verify literal README commands. | M |
| A4 | Tests, build, lint | PARTIAL | `pytest backend/tests -q`: 31 passed. Frontend `npm ci && npm run build`: passed. `ruff check backend`: failed 5 import-order errors. | Progress docs claim lint is clean, but CI and local lint fail. | Sort imports and rerun CI-equivalent lint. | S |
| A5 | CI exists and status | PARTIAL | `.github/workflows/ci.yml` exists. GitHub run 45027490897 failed at `Lint with Ruff`; run 45016382906 also failed. | Latest CI is red. | Fix lint and rerun CI. | S |
| A6 | Pinned dependencies | FAIL | `backend/pyproject.toml` uses lower-bound ranges; Docker bases use floating tags; frontend lockfile is exact. | Python dependencies are not fully pinned. | Replace ranges with exact versions and pin container digests/tags. | M |
| B1 | E2E ingestion and counts | PARTIAL | Mocked `audit/e2e.py`: project ready, 8 code units, 19 edges, 2 report chunks, commit SHA stored. | No real repository or live Docker run. | Run real pinned repository through live stack. | M |
| B2 | Syntax-aware parsing and call edges | PARTIAL | Fixture e2e returned 8 units/19 edges; unit tests cover parser/callgraph. | No 10-unit independent line-span spot-check was run. | Add automated spot-check report for 10 units. | S |
| B3 | Four retrieval strategies | PASS | `backend/app/retrieval/__init__.py`; tests `test_retrieval.py`; dev metrics recomputed for all four. | None in code/interface; live public benchmark absent. | Keep and extend held-out labelled evaluation. | S |
| B4 | Six categories and three levels | PARTIAL | All six category enum values and three difficulty enum values exist. 20 generated-question test exists, but live held-out scale absent. | Only 1-2 fixture candidates exist in rating output. | Run the 50-example question set. | M |
| B5 | Validators and fallback | PARTIAL | Tests cover invalid category/evidence/report substring and fallback. `backend/app/viva/validators.py` also implements duplicate detection. | Duplicate rejection and bad-LLM output were not all independently exercised in the audit. | Add direct audit cases for all five rejection rules. | S |
| B6 | Assessment, quote, deterministic score | PASS | `verify_quote`, `compute_score_from_marks`, `derive_rule_outcome` and tests at `backend/tests/test_assess_policy.py:13-63`; score function excludes answer length/tone. | Bias test scripts exist but no human-labelled results exist. | Complete answer evaluation and bias runs. | M |
| B7 | Both outcomes and policy | PASS | Turn stores `model_outcome` and `rule_outcome`; policy reads `rule_outcome` at `backend/app/viva/policy.py:73`. | Mock E2E produced a mismatch in one mock outcome, not in deterministic policy logic. | Add real data integration verification. | S |
| B8 | Adaptive policy and cap | PASS | Unit test covers every policy row and the 2-follow-up cap in `test_assess_policy.py:79-236`. | Browser/e2e outcome coverage was mock-only. | Retain tests and verify live UI. | S |
| B9 | Evidence feedback | PARTIAL | Session report and key-point evidence references use `path:start-end @ sha`; assessment feedback depends on model text and can lack direct evidence. | No deterministic guarantee that every feedback summary cites evidence. | Require evidence refs in assessment feedback validation. | M |
| B10 | Deterministic report numbers | PASS | `generate_session_report` computes averages and revision values in code. | LLM is not used for report arithmetic. | Add independent report recomputation test. | S |
| B11 | Frontend full viva and results | PARTIAL | Frontend build passed and pages exist; `/results` reads summary JSON. | No browser/Docker run. | Run browser walkthrough and record it. | M |
| B12 | Error cases | PARTIAL | Pydantic caps answer text at 4000 characters; unit tests cover common API cases. | Huge files, report without text layer, invalid URL, LLM 500/429, and non-English cases are not all exercised. | Add and run the audit matrix. | M |
| C1 | Three AI technique categories | PASS | RAG-style retrieval, agentic tool calling, and generative question/scoring/follow-up generation are genuinely present. | Evaluation of each is incomplete. | Complete human-labelled evaluation. | M |
| C2 | Agentic/RAG in deployed path | PASS | Session creation calls `generate_viva_question`; question generation has read-only code/report tools; tool loop is in `backend/app/viva/question_gen.py`. | Live deployed stack is not verified. | Browser/live-stack verification. | M |
| C3 | Real external integration | PARTIAL | GitPython clones local or remote repositories and checks pinned SHAs. | No verified GitHub API call or token use exists; `GITHUB_TOKEN` is unused. | Implement/verify a GitHub API metadata call or change the integration claim. | M |
| C4 | No AI deterministic work | PASS | Scoring arithmetic, report totals, evidence checks, validators and policy are coded. | Some feedback text is AI-generated appropriately. | Keep deterministic AI boundaries. | S |
| C5 | Not a thin wrapper | PASS | Parser, graph, retrieval, validators, policy, report and storage modules exist. | Some external-deployment evidence is missing. | Demonstrate in viva. | S |
| C6 | Full LLM observability | PASS | 114 `LLMCall` rows exist in the isolated DB; five latest rows showed purpose, model, prompt version, tokens, latency, cost and error. | Some historical rows are failures and cache data is from evaluation. | Show a clean live run. | S |
| C7 | Rate limit/cache | PARTIAL | RPM limiter, concurrency semaphore, cache and production bypass exist. | No `Retry-After` header handling was found. | Parse provider `Retry-After` and back off explicitly. | M |
| C8 | Prompt versioning/logging | PASS | v1/v2 prompt files exist and `LLMCall.prompt_version` is logged. | Prompt file commit history should be compared with test datasets. | Record prompt/dataset provenance. | S |
| D1 | 50 examples per component | FAIL | Injection 20; dev retrieval 4; test retrieval 1; question sheet 2; follow-up sheet 1; answer sheet 48 logical rows after CSV parsing. | No component has a complete labelled 50-example test set. | Complete 50-example labelled datasets and rerun. | L |
| D2 | Separate dev/test and no prompt tuning | NOT VERIFIABLE | Dev/test files exist, but git history and prompt/dataset provenance are not independently linked. | No clean-clone or commit comparison proves separation. | Document prompt/dataset commit SHAs and add a test split guard. | M |
| D3 | Metric scripts run | PARTIAL | Dev retrieval, injection, question, follow-up and perf runners ran; human scoring scripts refuse incomplete labels. | Test retrieval, agreement and scoring do not compute. | Complete labels and rerun full scripts. | L |
| D4 | Baselines | PARTIAL | Retrieval naive/bm25/hybrid/graph dev baseline exists; holistic and no-retrieval baselines are implemented. | Human-label baselines did not compute. | Complete labels and run baselines. | M |
| D5 | Real independent human labels | FAIL | All rater outcome/score/key-point columns are blank; independent rater identity is absent. | 50-answer and question/follow-up human data is missing. | Recruit/record two independent raters and fill sheets. | L |
| D6 | Agreement recomputation | NOT COMPUTED | Independent script found 0 complete numeric pairs. | No weighted kappa or Spearman can be recomputed. | Complete a rating sheet and rerun `audit/recompute.py`. | M |
| D7 | Independent Recall@5/MRR | PASS | `audit/recompute.py` reproduced naive 0.5/0.5, BM25 1.0/0.8333 MRR, hybrid 1.0/1.0 and graph 1.0/1.0. | Fixture-only, not held-out. | Recompute 50-example test set. | S |
| D8 | Results traceability | PARTIAL | `docs/RESULTS.md` is generated from JSON summaries. Independent retrieval numbers matched JSON. | Some performance and fixture values are sparse; model comparison is a failed run. | Trace and regenerate after every complete run. | S |
| D9 | Length/confidence bias | PARTIAL | Bias logic exists in `run_scoring_eval.py:141-165`. | No completed bias results exist. | Run after human-labelled answer candidates. | M |
| D10 | 20-case injection suite | PARTIAL | `injection_cases.jsonl` contains exactly 20 cases. One 1-case live smoke had 0 canary exposure and 0 mean score change. | The 20-case run is not complete. | Run all 20 and report attack success/control difference. | M |
| D11 | Error analysis with 10+ failures | FAIL | `failures.csv` has 68 rows, but cause is blank for all: `human_labeled_count=0`. | No grouped, actionable root-cause analysis exists. | Humans label causes and fixes; then rerun analysis. | M |
| D12 | Latency/cost/failures from LLMCall | PARTIAL | Perf summary exists and 114 logged calls exist. | No full rerun/query comparison table was generated. | Add an automated audit recomputation table. | M |
| D13 | Model comparison | FAIL | `eval/results/model_comparison_summary.json` status is `FAILED`; Qwen hit HTTP 429 output throughput. | No larger/smaller model comparison. | Confirm quota, rerun with lower limits. | M |
| E1 | Secret hygiene | PASS | `.env` is ignored and `.env.example` placeholders are present. Full git-history pattern scan found 0 key-like matches. | `.env` exists locally and must not be committed. | Keep ignored and rotate if exposed. | S |
| E2 | Untrusted data/tool safety | PASS | Prompt files and question flow include untrusted-data delimiters; five tools execute read-only DB/retrieval operations. | Tool loop was previously protocol-broken and was fixed, but no deployed-stack evidence. | Reverify tool round-tripping live. | S |
| E3 | Input limits/rate limits | PARTIAL | Answer 1-4000 length and model RPM/concurrency are present. | No API-wide request/file-size limit matrix or `Retry-After` handling. | Add request limits and provider-header handling. | M |
| E4 | No private/student data | PARTIAL | Only local fixture files/PDF were committed in observed files. | Full git history/private-attachment review was not exhaustive. | Run a gitleaks/full-history review. | S |
| F1 | Both member commits | FAIL | `git shortlog -sn HEAD/all`: 6 Hashim commits and 1 Copilot commit; Taimoor has no commit evidence. | Team requirement is not met. | Taimoor adds reviewed commits. | M |
| F2 | Branches and PRs | PARTIAL | Major branches exist; public GitHub API returned 0 pull requests. | Major work was not PR-reviewed. | Create PRs and reviews for major branches. | M |
| F3 | Required files and accuracy | PARTIAL | 10 required documentation files exist; `PROGRESS.md` claims lint-clean and CI-ready, disproved by local/CI lint. | Docs contain overclaims/smoke metrics that need caveats. | Correct remaining claims and add audit status. | S |
| G1 | Reasoning and six categories | PASS | Six categories are enum/UI values; evidence tools and implementation questions exist. | Full live category coverage not evaluated. | Complete 50-question test. | M |
| G2 | Syntax-aware retrieval | PASS | AST, exact spans, call graph and four retrieval strategies exist. | Cross-repository validation absent. | Pin and ingest 6-8 repositories. | L |
| G3 | Adaptive outcome separation | PASS | Four rule outcomes and separate policy branches exist. | Mock/live browser separation is not fully demonstrated. | Browser-run all four answers. | M |
| G4 | Evidence-based non-length scoring | PARTIAL | Marks and quote verification drive score; answer length/tone are not inputs to deterministic score. | Human-labeled bias results absent. | Complete bias evaluation. | M |
| G5 | Implementation, not ownership | PASS | No ownership scoring or “who wrote” claim was found in prompts/UI. | Not applicable. | Preserve. | S |
| G6 | Commit-tied questions | PARTIAL | Project and evidence reference commit SHA is stored/displayed. | Remote pinned SHA was only mocked/fixture-tested. | Verify against a real pinned remote commit. | M |
| G7 | 50 labels, baselines, agreement | FAIL | No 50-example human-labelled set or completed agreement metrics. | Core grading requirement missing. | Complete labels and agreement. | L |
| G8 | Question vs answer scoring | PARTIAL | Separate question and scoring scripts/sheets exist. | Human data absent in both. | Complete independent raters. | L |
| G9 | Evidence feedback | PARTIAL | Feedback and report include code/report evidence in parts. | Assessment feedback does not always require evidence references. | Enforce evidence references. | M |
| G10 | Difficulty/focus UI/API | PASS | UI controls and API enums exist. | Browser confirmation absent. | Add browser evidence. | M |
| G11 | Priority scope | PARTIAL | Ingestion, grounded questions, text sessions, follow-ups and reports are implemented. | 6-8 repository/public benchmark and deployment remain. | Finish evaluation/deployment. | L |
| H1 | Demo script | NOT VERIFIABLE | Docker and browser stack were unavailable. | Script cannot be followed literally. | Install Docker and run timed demo. | M |
| H2 | Injection/malformed-report demo | PARTIAL | One-case injection smoke completed; malformed report was not run. | Docker/browser failure cases absent. | Add and run failure demo cases. | M |
| H3 | Walkthrough/viva questions | PARTIAL | Walkthrough covers major modules and architecture. | Some claim details need live code/browser evidence. | Team peer walkthrough and rehearsal. | M |
| H4 | Implementation share | NOT VERIFIABLE | No proposal or F1-F7/X1-X4 feature list exists. | Exact proposal estimate impossible. | Supply proposal and score feature rows. | M |
| H5 | Human-task list | PASS | `HUMAN_TODO.md` is present and marks available items accurately; open deployment/evaluation/team items remain. | Human tasks need exact rerun commands; some are present in `eval/README.md`. | Keep updated after each human action. | S |

## 4. Fabrication and integrity findings

- No secret-like key pattern was found in the full Git history or working files except the ignored `.env`, whose line was redacted.
- No fabricated numeric `docs/RESULTS.md` entry was found for the retrieval smoke: `audit/recompute.py` independently reproduced all four fixture Recall@5/MRR/nDCG values.
- [PROGRESS.md](./PROGRESS.md) is not accurate in one major claim: it had described lint as clean; direct `ruff check backend` found five import-order errors.
- [PROGRESS.md](./PROGRESS.md) and earlier summaries also described evaluation as substantially complete, but the answer, question and follow-up human columns are blank and test retrieval has only one draft row.
- The 48 answer candidates and 20 injection cases are real generated/dataset rows, but they are not human ground truth.
- The model-comparison JSON is an honest failed run, not a fabricated metric.
- No evidence was found that a model filled the blank human rating cells.

## 5. Prioritised fix list

### P0

- **Restore CI and Docker startup:** Fix Ruff import order, replace or add Alembic migrations, and run `docker compose up --build`.
- **Block unverified evaluation claims:** Do not present fixture smoke metrics as course benchmarks. Complete human 50-example labels.
- **Fix team evidence:** Add Taimoor Ahmad commits and create branch pull requests.

### P1

- Complete 6-8 pinned repository retrieval labels.
- Complete question, answer and follow-up rater sheets and report independent agreement.
- Complete 20-case injection and length/confidence bias runs.
- Add real `Retry-After` handling.
- Add real GitHub API integration or remove the integration claim.
- Add a proposal document and exact F1-F7/X1-X4 scope matrix.

### P2

- Pin exact backend dependencies and container images/digests.
- Add more direct audit tests for malformed reports, huge files, 429 and invalid URLs.
- Add frontend browser loading/error evidence and deployment URL after deployment.

## 6. What only humans can still do

- Independent rater 1 and rater 2 labels for at least 50 examples per component.
- Verification and pinning of 6-8 public repositories.
- Team member commits and a peer walkthrough.
- Docker/browser verification and public deployment credentials.
- Supervisor approval evidence is already marked complete by the team.
- Rehearse and perform the live demo/viva.

## 7. Assignment 3 rubric mapping

### Proposal quality

The repository does not include a separate proposal, feature matrix or F1-F7/X1-X4 scope list, so proposal quality and exact scope coverage cannot be verified.

### Use of generative AI

Generative AI is used for question text, key-point marks, feedback and follow-up text. Agentic tool calling and RAG-style retrieval are genuine code paths. The main missing part is human-labelled evidence that these components meet the rubric.

### Implementation progress

Core engineering is substantially implemented: ingestion, retrieval, validation, adaptive policy, sessions, reports and frontend exist. Docker reproducibility and public deployment are not verified.

### AI component evaluation

This is the largest failure. The four-query fixture retrieval smoke passes, but the course-relevant 50-example test sets, independent human raters, agreement, scoring bias, 20-case injection run and model comparison are incomplete.

### Live demonstration and viva

The demo and walkthrough are present, and unit tests cover major policy decisions, but Docker/browser/live-session evidence is unavailable. Every team member must still demonstrate and explain the code.
