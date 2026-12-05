# Submission Build Progress

## Current phase
Phase 4 — artifacts rebuilt, structurally verified, and visually reviewed; awaiting human confirmations.

## Verified inputs
- Repository: `https://github.com/50022005/Viva_Prep`
- Current HEAD: `45ef6687f4f487de1be7ade8e4eb681275c15dfd`
- Track: Pure Product (provided in the assignment request).
- Supervisor: Dr. Akhtar Jamil (from `docs/instructor_approval_reply.txt`).
- Confirmed team and section: Muhammad Hashim Rahim (23i-0028), Taimoor Ahmad (23i-0639), Rayyan Azmat (22P-0507), Section A.
- Official Assignment 3 brief/rubric and approval correspondence exist under `docs/`.
- The brief requires thirteen proposal sections, a Pure Product acceptance/test plan, a funding/business canvas, AI evaluation, and an Assignment 3 package.
- Google for Startups Cloud Program official page was reachable; Ignite's official site confirms a National Incubation Centers program. NIC Islamabad's current call/eligibility/application details were not verified.
- Evaluation summaries exist under `eval/results/`; the held-out retrieval summary is awaiting labels.

## Missing or unresolved
- No original `proposal_draft` was found.
- Demo date/slot are not recorded.
- The team has chosen to submit without a public deployment. Docker/browser execution is not verified.
- Rating CSVs contain completed `rater1`/`rater2` columns, but no `raters.md` or identity record was found. Do not attribute these ratings to authors or independent raters without confirmation.
- Failure-review worksheet is `eval/results/failures.csv`: the user's latest edit marks 71 rows `confirmed` and 7 `needs_investigation`. The package snapshot is `submission/07_Evaluation_Data/failures.csv`.
- `docs/RESULTS.md` and `AUDIT_REPORT.md` have older claims that conflict with current evaluation summaries/data; the submission will use current `eval/results/` and disclose the discrepancy.

## Completed
- Initial inventory, copied the available original brief/rubric and approval correspondence into `submission/inputs/`, and created a `group_info.yaml` template populated only with known details.
- Read the official Assignment 3 brief and rubric, current project docs, current evaluation JSON summaries, rating sheets, and `llm_call` aggregates.
- Installed the missing pinned build dependency `python-pptx==1.0.2`.
- Added `submission/build.py`, `submission/verify.py`, `submission/requirements.txt`, and the root `make submission` target.
- Generated proposal DOCX/PDF, approval/track/AI-declaration PDFs, 14-slide PPTX/PDF with speaker-note sources, evaluation-data bundle, checklist, and ZIP.
- Rebuilt with current sources and ran `python submission/verify.py`: PASS, zero errors. The proposal is 9 PDF pages (8 main-text pages); the slide deck is 14 slides; the approval evidence PDF is 4 pages, with its feedback-response table on one page.
- Visually checked the rendered proposal pages, all slides via the full-deck contact sheet, and the approval, track-declaration, and AI-declaration pages. Fixed clipped approval-email text and chart labels and moved performance notes clear of the slide footer.
- The ZIP opens, contains 29 entries (including the failure-review CSV), excludes input/internal files, and passed the configured secret-pattern scan; it is a draft until human TODOs are resolved and the package commit is made.

## Next actions for a fresh session
1. Complete the human actions in `submission/SUBMISSION_TODO.md`, especially failure-row review, rater provenance confirmation, signatures, course/demo details, and missing evidence.
2. After any edits, run `make submission` (or `python submission/build.py` followed by `python submission/verify.py`).
3. Commit the final package, rebuild `04_Links.md` and the ZIP so the package SHA is current, then submit.
