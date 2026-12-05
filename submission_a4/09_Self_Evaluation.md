# VivaPrep: Draft Group Self-Evaluation (Assignment 4 — Pure Product)

**Team:** Muhammad Hashim Rahim (`23i-0028`), Taimoor Ahmad (`23i-0639`), Rayyan Azmat (`22P-0507`) | **Supervisor:** Dr. Akhtar Jamil (`FAST NUCES, Islamabad Campus`, Sec `A`) | **Commit:** `fe4c5be`

## Rubric Alignment (Checkpoints B1–G1)

| Checkpoint | Draft Level | Verified Evidence | Remaining Gap |
|---|---|---|---|
| **E1** System description (4) | Partial (~60%) | `01_Demo_Paper.pdf` (4 pages) with TikZ architecture & AI/deterministic table | Insert real UI screenshots |
| **E2** AI components & eval (4) | Partial (~60%) | All AI components justified with prompt versions & safeguards; smoke evals wired | Human labels missing; comparison model hit HTTP 429 |
| **E3** Demo scenario & writing (4) | Partial (~60%) | IEEEtran 4 pages, 8 verified citations (`reference_check.csv`), 2 failure cases | Add live UI screenshots |
| **E4** Product eval report (8) | Partial (~60%) | `02_Product_Evaluation_Report.pdf` & `.docx`: 13/13 functional, 68/68 backend, perf/safety smoke | Needs 50+ injection, 200+ perf requests, 2-rater labels |
| **E5** Product documents (5) | Full (100%) | `03_Product_Documents/` (`PRD.md`, `API_GUIDE.md`, `api_reference.html`, `USER_GUIDE_AND_RUNBOOK.md`) | Add screenshots to User Guide |
| **F1** README (1) | Full (100%) | `04_Shared_Docs/README.md` with setup, Docker, tests, evals, live URLs | None |
| **F2** Architecture doc (2) | Full (100%) | `04_Shared_Docs/ARCHITECTURE.md` with Mermaid diagram & AI/deterministic table | None |
| **F3** AI card (2) | Full (100%) | `04_Shared_Docs/AI_CARD.md` verified against `docs/AI_INVENTORY.md` | None |
| **F4** Investor pitch (5) | Partial (~60%) | `07_Investor_Pitch.html` (9 main + 3 appendix slides, Lean Canvas, speaker script) | Fill funding/pricing/2 seed sources |
| **G1** Live demo (3) | Partial (~60%) | `10_Demo_and_Viva_Prep/DEMO_SCRIPT.md` + live Vercel/Railway URLs + 2/2 Playwright E2E | Team rehearsal & `smoke_deployed.py` |
| **G2** Viva (8/member) | N/A (Oral) | `VIVA_PREP_Hashim.md` & `VIVA_PREP_Taimoor.md` prepared | Individual oral defense |

## Deductions Self-Check
- **Thin wrapper / AI for deterministic work:** Clear (AST, call graph, RRF, validators, scoring, timers, mutation keys are deterministic).
- **Unreproducible results / unverified references:** Clear (all numbers traced to `eval/results/`; 8/8 citations verified).
- **Exposed secrets:** Clear (Gitleaks scanned 21 commits, 0 leaks).
- **AI tool declaration:** Drafted in `08_AI_Tool_Declaration.pdf`; awaiting final member confirmation & signatures.

