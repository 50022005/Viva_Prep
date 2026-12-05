# VivaPrep: Assignment 4 Written Work, Documents, Pitch and Submission Package

Run this **after** `VIVAPREP_A4_BUILD_PROMPT.md` has finished (or while it is in its last phases), in a fresh session on a clean checkout. The product, evaluation scripts and results already exist. Your job is to produce the final written deliverables for the **Pure Product** track, honestly and consistently, and to package everything for submission. Work autonomously, phase by phase, and keep `submission_a4/PROGRESS.md` current so a fresh session can resume.

## 0. Ground rules (violations cost marks, up to a zero for the written work)

1. **Nothing invented.** Every number, name, date, link, quote and claim must come from a file in this repository, from `submission_a4/inputs/`, or from a command you ran. If something is missing, write a visible `[TODO: exactly what is needed]`, add it to `submission_a4/SUBMISSION_TODO.md`, and continue. Never fill a gap with a plausible value.
2. **References must be real.** Cite only sources you have verified in this session (through the Crossref, arXiv or DOI resolver, or the publisher's page): record each in `paper/reference_check.csv` with key, title, authors, venue, year, DOI or URL, the method of verification, and status. Anything you cannot verify is excluded from the paper and listed in the TODO file. Never cite from memory. Do not make up page numbers, venues or authors.
3. **Results only from `eval/results/`** (and the `llm_call` table, `eval/results/functional.json`). If something is `NOT COMPUTED` or human labels are missing, say so in the text. State who the raters were; if they were the authors, say so.
4. **Do not change application code.** Record any defect or false claim you find in the repository documents in `submission_a4/SUBMISSION_TODO.md`.
5. **Rebuildable:** write `submission_a4/build.py` and a `make submission` target that regenerate every output from sources, so the numbers update when evaluations are rerun.
6. Never print or store secrets. Screenshots must come from the real running application, never mocked.

## 1. Inputs

Read `submission_a4/inputs/` (create templates for anything missing and list it in the TODO file): `group_info.yaml` (project title, track Pure Product, supervisor name, members Hashim Rahim 23i-0028 and Taimoor Ahmad 23i-0639, section, repository URL, deployed URL, demo slot, team decisions on funding amount and pricing), `supervisor_approval.txt`, `supervisor_reply.txt`, and any supervisor reply to the scope changes. Also read: `README.md`, `docs/*` (architecture, results, decisions, scope changes, eval design, AI inventory, openapi.json, walkthrough, demo script, AI tool declaration), `submission/` (Assignment 3 package, including the proposal and its Lean Canvas and funding research), `eval/results/*.json`, `AUDIT_REPORT.md` if present, `git shortlog -sn`, and the Assignment 4 rubric requirements below.

## 2. What the graders check (build to this)

- **E1 System description (4):** problem, users, system overview and architecture presented clearly in the demonstration paper.
- **E2 AI components and evaluation summary (4):** each AI component justified; evaluation results summarised.
- **E3 Demonstration scenario and writing (4):** realistic scenario and limitations; template followed; **4 to 6 pages**; clear and correctly referenced.
- **E4 Product evaluation report (8):** functional test cases with pass rate, AI evaluation results, performance and cost, safety tests, all shown with evidence.
- **E5 Product documents (5):** product requirements document with acceptance criteria, API documentation, user guide with deployment runbook.
- **F1 README (1), F2 architecture document (2), F3 AI card (2), F4 investor pitch (5):** about five minutes, 8 to 10 slides covering problem, solution, market, business model, costs, competition, team and funding request, with the updated Lean Canvas included.
- **G1 demonstration (3) and G2 viva (8 per member):** main workflows and AI components shown live, at least two difficult or failure cases, every member presents; each member explains architecture, AI components, evaluation, written work and their own code.
- **Deductions:** results that cannot be reproduced or references that do not exist; missing AI tool declaration; thin-wrapper or AI-for-deterministic-work findings; exposed secrets.

## 3. Deliverables

Create `submission_a4/` with:

| # | File | Content |
|---|---|---|
| 1 | `01_Demo_Paper.pdf` and `paper/` source | System demonstration paper |
| 2 | `02_Product_Evaluation_Report.pdf` and `.docx` | Product evaluation report |
| 3 | `03_Product_Documents/` | PRD, API documentation, user guide with deployment runbook |
| 4 | `04_Shared_Docs/` | README, architecture document, AI card |
| 5 | `05_Links.md` | Repository (note: instructor access required), deployed URL, commit SHA |
| 6 | `06_Evaluation_Data/` | Datasets and result files, or access instructions, with a README |
| 7 | `07_Investor_Pitch.pptx` and `.pdf` | 8 to 10 slides plus appendix with the updated Lean Canvas, and a timed speaker script |
| 8 | `08_AI_Tool_Declaration.pdf` | Final declaration |
| 9 | `09_Self_Evaluation.md` and `.pdf` | Draft group self-evaluation against the rubric |
| 10 | `10_Demo_and_Viva_Prep/` | Final demo script, per-member viva prep |
| 11 | `SUBMISSION_CHECKLIST.md`, `CONSISTENCY_REPORT.md`, `SUBMISSION_TODO.md` | Status and checks |
| 12 | `VivaPrep_Assignment4_Submission.zip` | Items 1 to 10 and the checklist, without `inputs/` or internal TODO files |

## 4. Specifications

### 4.1 System demonstration paper (items 1)
- **Format:** IEEE conference template (LaTeX, `IEEEtran`) or Springer LNCS; deliver the PDF and all source files. Compile with `tectonic` or `pdflatex`; install what is needed. **4 to 6 pages including references**; check the page count after compiling.
- **Style:** a demonstration paper in the manner of the demo tracks of ACL, EMNLP, AAAI and CIKM. Sections: abstract; introduction (problem, users, contributions); related work (the tool review, with verified references only); system overview and architecture (figure); AI components and the justification of each (the alternatives compared and the final choice, from `eval/results/`); evaluation summary (compact tables: retrieval, question quality, scoring with agreement, hallucination, injection, latency and cost); demonstration scenario (a realistic walkthrough including at least two difficult or failure cases, with real screenshots); limitations and ethics (including that it measures implementation understanding, not authorship, and the rater limitations); conclusion; references.
- **Numbers:** every number in the paper traces to a result file; add a hidden comment or a `paper/NUMBER_SOURCES.md` listing the source for each.
- **Related work topics to find and verify sources for** (do not cite until verified): viva or oral-exam simulators using LLMs, AI interview-preparation tools, retrieval-augmented generation, hybrid retrieval and reciprocal rank fusion, code retrieval with syntax trees and call graphs, LLM-as-judge and its calibration against humans, prompt injection in LLM applications, inter-rater agreement (Cohen's kappa).

### 4.2 Product evaluation report (item 2)
Sections: scope and method; test environment (commit SHA, models, prompt versions, dates); **functional tests** (table of every case from `functional.json` with ID, criterion, result, overall pass rate, failures explained); **AI evaluation** for every component (datasets and sizes, splits, raters, metrics, baselines, alternatives and decision, statistics, human agreement, hallucination, error analysis with examples and fixes); **performance and cost** (median and p95 latency, cost per request and per session, failure and fallback rates, load conditions); **safety tests** (injection attack success rates, out-of-scope, noisy and malformed inputs, data isolation tests); limitations; reproducibility instructions with exact commands. Appendices: full test-case list, confusion matrices, failure examples. Evidence references (file path and field) next to every table.

### 4.3 Product documents (item 3)
1. **Product requirements document:** problem, personas and users, goals and non-goals, feature list with IDs and priority (the proposal's F and X features, with final status), **acceptance criteria per feature with IDs**, non-functional requirements (performance, security, privacy, cost), traceability matrix mapping each criterion to its test case ID and result, risks, open issues.
2. **API documentation:** generated from `docs/openapi.json`, plus a human-readable guide: authentication, rate limits, error format, examples with `curl`, a typical workflow; also a static HTML reference (for example Redoc) in the folder.
3. **User guide and deployment runbook:** student guide with real screenshots (create a project, start a viva, read feedback, flag feedback, explain mode, mock viva, question bank, progress, version comparison); troubleshooting; runbook with prerequisites, environment variables table, deployment steps for the frontend and backend, migrations, health checks, monitoring (observability page), backups and restore, rollback, key rotation, data deletion, known limits (rate limits of the model provider).

### 4.4 Shared documents (item 4)
- **README:** purpose, setup, run with Docker, run tests, run evaluations, deployment link, current status.
- **Architecture document:** architecture diagram, components and responsibilities, data model, and the table of which parts use AI and which use deterministic code (verify each row against the code).
- **AI card:** for each AI component (retrieval embeddings, question generator, answer assessor, follow-up generator, claim extractor, explanation and feedback writer, any judge): models and exact versions, prompt versions, purpose, data involved, evaluation results (with file references), known limitations, risks and safeguards. Use `docs/AI_INVENTORY.md` as the base and check it against the code and results.
Diagrams are built in code (Graphviz, Mermaid CLI or matplotlib), at 200 dpi or vector, captioned and referenced.

### 4.5 Investor pitch (item 7)
- **Format:** 8 to 10 main slides plus appendix; a speaker script that fits about five minutes (time it by word count and state it per slide). Slides: problem; solution; product (real screenshots or a short flow); target market; business model; running costs; competition; team; funding request and intended use; (optionally traction or results). Appendix: the **updated Lean Canvas** (start from the Assignment 3 one and change what the project taught the team), unit economics, evaluation highlights.
- **Honesty:** costs come from the measured cost per request and per session and the hosting plan actually used. Market figures must be sourced and verified or clearly labelled as assumptions with the method (for example departments times assumed price); never state a market size you cannot trace. The funding amount and use of funds are the team's decision: take them from `group_info.yaml` or write `[TODO]`. Competition comes from the verified tool review. Seed funding sources (at least two) must have current eligibility checked again; cite the pages.

### 4.6 Demonstration and viva preparation (item 10)
- Final `DEMO_SCRIPT.md`: timed, with who presents which part (both members), the live workflow, the AI components in action, and **at least two difficult or failure cases** (for example a prompt-injection repository, a report that contradicts the code, an LLM outage with fallback, a malformed PDF) with the exact expected behaviour. Run each step against the running system and record that it behaves as written, or fix the script.
- `VIVA_PREP_<member>.md` for each member: 10 questions per area (architecture, each AI component, evaluation and statistics, written work, deployment, security) with short model answers drawn from the repository, plus a factual summary of that member's commits from git (counts, areas touched). No judgement about contribution; facts only.

### 4.7 Self-evaluation (item 9)
Fill a draft of the course form for checkpoints B1 to G1 (Pure Product Stage E rows only). For each: proposed self-score using the rubric's levels (full, partial about 60 percent, minimal about 30 percent, missing), the evidence (file, command output or result), and the gap. Be conservative; mark G2 as the viva and leave individual percentages to the members. Add a deductions check: thin wrapper, AI used for deterministic work, unreproducible results, references, secrets, AI tool declaration. The team decides the final scores.

### 4.8 AI tool declaration (item 8)
Factual and verifiable from the repository and documents: the coding agent(s) used to build the code, the hosted models inside the product, tools used to draft documents, purpose of each, what the team reviewed or wrote by hand. Mark anything unverifiable `[TODO: confirm]`; the members must confirm before submitting.

## 5. Verification (run `submission_a4/verify.py`, write `CONSISTENCY_REPORT.md`)
1. **Number tracing:** every number in the paper, report, pitch and AI card matches a field in `eval/results/`, the `llm_call` table or `functional.json`; list and fix any that do not.
2. **Reproducibility check:** pick at least three metrics, rerun their scripts, and confirm the documents match; report differences.
3. **References:** every citation is in `reference_check.csv` with status verified; no unverified citation appears in any document.
4. **Names, roll numbers, title, track, commit SHA** are identical everywhere.
5. **Page and slide counts:** paper 4 to 6 pages; pitch 8 to 10 main slides.
6. **Placeholders:** list every remaining `[TODO` and its location.
7. **Rendering check:** convert PDFs and slides to images, open every page, look for cut-off text, overlaps, unreadable tables and missing figures; fix them.
8. **Links and zip:** repository URL, deployed URL and commit SHA are consistent; the zip opens, contains only intended files, and passes a secret scan.
9. **Claims check:** search all documents for statements about authorship detection, guaranteed accuracy or unmeasured claims and remove or qualify them.

## 6. Finish
Write `SUBMISSION_CHECKLIST.md` with each submission item (paper PDF and sources, evaluation report, product documents, README, architecture document, AI card, repository and deployment links, evaluation datasets and results, pitch slides with Lean Canvas, AI tool declaration) marked `READY`, `NEEDS HUMAN INPUT` or `MISSING`. List every human action still needed in `SUBMISSION_TODO.md` (confirm the AI declaration, decide the funding request, deploy and add the URL, finish the ratings, give the supervisor access to the repository, rehearse the demo, sign the self-evaluation form). Print a short summary and stop.
