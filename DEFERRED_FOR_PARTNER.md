# Deferred Work for Partner (Post-Docs Handoff)

The core Assignment 4 documents, LaTeX sources, HTML pitch, and verification scripts are prepared in `submission_a4/`. The following items are deferred for the next team member to complete:

## 1. Supervisor Emails & Scope Confirmation
- Copy `approval.pdf` and `submission_a3/` (not in this checkout yet) into `submission_a4/inputs/`.
- Paste supervisor approval email into `submission_a4/inputs/supervisor_approval.txt`.
- Paste supervisor reply on JS/TS deferral & proposal criteria into `submission_a4/inputs/supervisor_reply.txt`.

## 2. Live Deployment & Links (URLs Added)
- **Frontend:** https://vivaprep-frontend.vercel.app/
- **Backend:** https://vivaprep-production.up.railway.app/
- Run `python scripts/smoke_deployed.py --base-url https://vivaprep-production.up.railway.app --repo-url <small-python-repo>` and `python scripts/export_openapi.py https://vivaprep-production.up.railway.app`.

## 3. Real UI Screenshots
Capture real screenshots from the running app (local Compose or deployed URL) and insert them into:
- `submission_a4/paper/main.tex` (Demo Scenario)
- `submission_a4/03_Product_Documents/USER_GUIDE_AND_RUNBOOK.md` (Project creation, conflict view, adaptive viva, explain/mutation modes)
- `submission_a4/07_Investor_Pitch.html` (Slide 4: Product)

## 4. Pitch & Business Decisions (for `07_Investor_Pitch.html` & `group_info.yaml`)
- **Demo slot:** Assigned live defense date/time from course schedule.
- **Funding amount:** Seed ask for the investor pitch (Slide 9).
- **Pricing:** Chosen B2B/B2C pricing tier (Slide 5, Slide 6, Lean Canvas).
*(Note: 2 verified seed funding sources — Ignite NGIRI & NIC Islamabad — are already added to `group_info.yaml` and Slide 9.)*

## 5. Team Attribution, Human Evals & Final Packaging
- Resolve Rayyan Azmat (`22P-0507`) vs. Hashim Rahim (`23i-0028`) / Taimoor Ahmad (`23i-0639`) in `docs/AI_TOOL_DECLARATION.md` and `submission_a4/08_AI_Tool_Declaration/main.tex`.
- Complete blind 2-rater human labels in `eval/datasets/` (if required before submission) and re-run `eval/scripts/make_results_md.py`.
- Compile all 4 LaTeX `.tex` files to PDFs, run `python3 submission_a4/verify.py`, and package `VivaPrep_Assignment4_Submission.zip`.

