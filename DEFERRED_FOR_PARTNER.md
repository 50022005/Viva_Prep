# Deferred Work for Partner (Post-Docs Handoff)

The core Assignment 4 documents, LaTeX sources, HTML pitch, and verification scripts are prepared in `submission_a4/`. The following items are deferred for the next team member to complete:

## 1. Supervisor Emails & Scope Confirmation
- Paste supervisor approval email into `submission_a4/inputs/supervisor_approval.txt`.
- Paste supervisor reply on JS/TS deferral & proposal criteria into `submission_a4/inputs/supervisor_reply.txt`.

## 2. Live Deployment & Links
- Deploy backend + PostgreSQL (`pgvector`) (e.g., Railway) and frontend (Vercel).
- Run `python scripts/smoke_deployed.py --base-url <backend-url> --repo-url <small-python-repo>` and `python scripts/export_openapi.py <backend-url>`.
- Fill `deployed_url` and `backend_url` in `submission_a4/inputs/group_info.yaml`, `submission_a4/05_Links.md`, and `submission_a4/04_Shared_Docs/README.md`.

## 3. Real UI Screenshots
Capture real screenshots from the running app (local Compose or deployed URL) and insert them into:
- `submission_a4/paper/main.tex` (Demo Scenario)
- `submission_a4/03_Product_Documents/USER_GUIDE_AND_RUNBOOK.md` (Project creation, conflict view, adaptive viva, explain/mutation modes)
- `submission_a4/07_Investor_Pitch.html` (Slide 4: Product)

## 4. Pitch & Business Decisions (for `07_Investor_Pitch.html` & `group_info.yaml`)
- **Demo slot:** Assigned live defense date/time from course schedule.
- **Funding amount:** Seed ask for the investor pitch (Slide 9).
- **Pricing:** Chosen B2B/B2C pricing tier (Slide 5, Slide 6, Lean Canvas).
- **2 seed funding sources:** Two real seed/grant programs (e.g., university/national/accelerator grants) with verified current eligibility URLs.

## 5. Team Attribution, Human Evals & Final Packaging
- Resolve Rayyan Azmat (`22P-0507`) vs. Hashim Rahim (`23i-0028`) / Taimoor Ahmad (`23i-0639`) in `docs/AI_TOOL_DECLARATION.md` and `submission_a4/08_AI_Tool_Declaration/main.tex`.
- Complete blind 2-rater human labels in `eval/datasets/` (if required before submission) and re-run `eval/scripts/make_results_md.py`.
- Compile all 4 LaTeX `.tex` files to PDFs, run `python3 submission_a4/verify.py`, and package `VivaPrep_Assignment4_Submission.zip`.

