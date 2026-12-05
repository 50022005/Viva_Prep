# Submission TODO

- [ ] Provide the missing original `proposal_draft` so the final proposal can be compared against and preserve its intended structure/content.
- [x] Team roster and section supplied: Muhammad Hashim Rahim (23i-0028), Taimoor Ahmad (23i-0639), and Rayyan Azmat (22P-0507); Section A.
- [ ] Provide the demonstration date and slot, if assigned.
- [x] Deployment decision: the team will submit without a public deployment. The repository reproduction command is `docker compose up --build`; Docker/browser execution was not verified in this environment.
- [ ] Identify the people behind `rater1` and `rater2` in the question, answer, and follow-up sheets, and confirm whether they are authors. The repository has no `raters.md` or other identity record.
- [ ] Confirm that the filled rating sheets represent genuine human ratings and independently review them before describing them as human evaluation.
- [ ] Provide the monthly session-volume assumption and expected live-viva model mix if a numeric monthly cost total is required.
- [ ] Provide a sourced market-size/user-count estimate if the proposal must claim a numeric addressable market; none is recorded in the repository.
- [ ] Check the current National Incubation Center Islamabad intake, eligibility, and application process from its official source. Ignite's official site confirms the NIC program but did not expose current Islamabad call details during research.
- [ ] Review the current Google for Startups Cloud Program application page before applying; program terms and eligibility may change.
- [ ] Sign the track declaration.
- [ ] Confirm the AI-tool declaration and the exact team roles/milestones for Assignment 4.
- [ ] Verify the original supervisor approval email and reply copied into `submission/inputs/`; confirm the suggestion-response table.
- [ ] Commit the final package changes and regenerate `04_Links.md` and the ZIP so the submitted SHA includes the package.
- [ ] Resolve the 7 failure rows marked `needs_investigation` in `eval/results/failures.csv`; 71 are marked `confirmed`. Verify that those labels reflect actual evidence review, then run `python eval/scripts/error_analysis.py` to refresh the summary; it preserves review fields by ID.
- [ ] Create and human-verify the 50 held-out retrieval queries/evidence labels, index the pinned repositories, then rerun the retrieval test split.
- [ ] Resolve the discrepancy between current evaluation files and older claims in `docs/RESULTS.md` / `AUDIT_REPORT.md` before treating those older statements as current.
