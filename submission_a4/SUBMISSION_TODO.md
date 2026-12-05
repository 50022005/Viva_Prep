# Submission TODO (`submission_a4/`)

Human actions required before generating the final `VivaPrep_Assignment4_Submission.zip`:

1. **Compile LaTeX to PDFs:**
   - `submission_a4/paper/main.tex` -> `01_Demo_Paper.pdf` (verify **4–6 pages** including references).
   - `submission_a4/02_Product_Evaluation_Report/main.tex` -> `02_Product_Evaluation_Report.pdf`.
   - `submission_a4/08_AI_Tool_Declaration/main.tex` -> `08_AI_Tool_Declaration.pdf`.
   - `submission_a4/09_Self_Evaluation/main.tex` -> `09_Self_Evaluation.pdf`.
2. **Fill `submission_a4/inputs/`:**
   - Complete `group_info.yaml` (university, section, supervisor name, repo URL, deployed URL, demo slot, funding request amount, pricing, 2 verified seed funding sources).
   - Paste supervisor approval and JS/TS deferral reply into `supervisor_approval.txt` and `supervisor_reply.txt`.
3. **Resolve Member Attribution:**
   - Align `docs/AI_TOOL_DECLARATION.md` (which mentions Rayyan Azmat `22P-0507`) with Hashim Rahim (`23i-0028`) and Taimoor Ahmad (`23i-0639`), and add their review commit SHAs in `08_AI_Tool_Declaration/main.tex` and `VIVA_PREP_*.md`.
4. **Live Deployment & Screenshots:**
   - Deploy backend + frontend, run `scripts/smoke_deployed.py` and `scripts/export_openapi.py`, update `05_Links.md`, and capture real UI screenshots for the Demo Paper, User Guide, and Pitch.
5. **Evaluation Labels (if completing before submission):**
   - Collect blind two-rater labels on `eval/datasets/*.csv` and `retrieval_test.jsonl`, rerun `eval/scripts/make_results_md.py`, and refresh numbers.
6. **Rehearse & Package:**
   - Run `python submission_a4/verify.py`, rehearse `10_Demo_and_Viva_Prep/DEMO_SCRIPT.md`, and package the zip when ready.

