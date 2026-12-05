# VivaPrep — Final Timed Live Demo Script (10 Minutes)

**Presenters:** Hashim Rahim (`23i-0028`) & Taimoor Ahmad (`23i-0639`)
**Target Environment:** Deployed Live App (https://vivaprep-frontend.vercel.app/ | API: https://vivaprep-production.up.railway.app/) or `docker compose -f docker-compose.prod.yml up`

| Time | Presenter | Step & Action | Expected System Behaviour |
|---|---|---|---|
| 0:00–1:30 | Hashim | **1. Login & Ingest:** Register/log in, submit pinned Python GitHub repo + sample PDF report. | Repo clones at pinned SHA, AST parses `CodeUnit`s & `Edge`s, report chunks saved; project reaches `ready`. |
| 1:30–2:30 | Hashim | **2. Retrieval & Conflict Check:** Open project dashboard, run `/analyze-report`. | Displays indexed units/call graph and typed claim statuses (`supported` vs. `contradicted`). |
| 2:30–4:30 | Taimoor | **3. Adaptive Viva Session:** Start intermediate session, answer 1st question partially, then answer follow-up. | Question cites exact file/line span; partial answer triggers adaptive follow-up; deterministic score & feedback shown. |
| 4:30–6:00 | Taimoor | **4. Explain & Mutation Modes:** Open Explain-This-Function, then solve an in-memory Mutation challenge. | Explain pins caller/callee context; Mutation grades against deterministic key while indexed source stays unchanged. |
| 6:00–7:15 | Hashim | **5. Timed Mock, Versions & Observability:** Show timed session expiry/question bank & `/admin/observability`. | Observability shows per-purpose latency, tokens, cost (`$0.002527` smoke), and fallback counts. |
| 7:15–8:30 | Hashim | **6. Difficult Case 1 — Report-Code Contradiction / Injection:** Upload report claiming non-existent endpoint or containing prompt-injection text. | Claim checker marks claim `contradicted`; Q-gen excludes contradicted chunk; delimited prompt ignores injection (`0.0` canary leak). |
| 8:30–9:45 | Taimoor | **7. Difficult Case 2 — Invalid Input / Fallback & Review Flag:** Submit non-GitHub URL (422) or oversized PDF (413), and flag a viva turn for review. | Returns clean HTTP 422/413 error; turn flag inserts once into `review_queue` (duplicate rejected); fallback/needs-review protects session. |
| 9:45–10:00 | Both | **8. Wrap-Up:** Show session report & revision plan; invite examiner questions. | Deterministic category/difficulty breakdown and evidence-cited revision priorities displayed. |

*(Pre-demo check: run each step against the live/Compose app before the defense slot and record any UI changes.)*

