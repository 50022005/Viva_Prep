# VivaPrep

**Evidence-grounded oral defense (viva) preparation for software & AI courses.**  
*AI proposes. Deterministic code decides.*

[![Live Frontend](https://img.shields.io/badge/Frontend-Vercel-000000?logo=vercel)](https://vivaprep-frontend.vercel.app/)
[![Live API](https://img.shields.io/badge/API-Railway-0B0D0E?logo=railway)](https://vivaprep-production.up.railway.app/health)
[![Track](https://img.shields.io/badge/Track-Pure%20Product-2563eb)](#)

> **Team:** Muhammad Hashim Rahim (`23i-0028`) · Taimoor Ahmad (`23i-0639`) · Rayyan Azmat (`22P-0507`)  
> **Supervisor:** Dr. Akhtar Jamil · FAST NUCES, Islamabad Campus (Section A)

---

## Live Links

| Service | URL |
|---|---|
| **Web App (Vercel)** | https://vivaprep-frontend.vercel.app/ |
| **Backend API (Railway)** | https://vivaprep-production.up.railway.app/ |
| **Health Check** | https://vivaprep-production.up.railway.app/health |

---

## What It Does

VivaPrep ingests a pinned Python GitHub repository and optional PDF project report, builds a syntax-aware AST index and call graph (`PostgreSQL + pgvector` & `BM25`), and runs structured viva practice under deterministic guardrails.

- **Adaptive Viva:** 6 question categories, difficulty/focus controls, quote-verified key-point marking, and deterministic follow-up transitions.
- **Explain-This-Function:** Pin any indexed function and defend it with caller/callee graph context.
- **In-Memory Mutation Debugging:** Safe AST mutations (comparison flips, range bounds, arg swaps, guard removals) graded against deterministic server-side keys.
- **Report-vs-Code Conflict Checker:** Extracts typed claims (files, Python symbols, dependencies, endpoints) from PDFs, verifies them against the pinned commit, and excludes contradicted chunks from question generation.
- **Timed Mock Vivas & Version Comparison:** Server-enforced deadlines, question bank, revision plans, and commit-to-commit score deltas.
- **Observability & Safety:** Per-call LLM telemetry (`/admin/observability`), student feedback flagging (`/admin/review-queue`), fallback chain (`gpt-oss-120b` → `qwen3.8-27b` → deterministic template), and Fernet-encrypted per-user GitHub tokens.

---

## Quick Start

### Docker Compose (Recommended)
```bash
cp .env.example .env
# Add GROQ_API_KEY to .env for live LLM calls
docker compose up --build
```
- **Frontend:** http://localhost:3000  
- **Backend API:** http://localhost:8000  
- **Swagger Docs:** http://localhost:8000/docs  

### Local Backend (SQLite Fallback)
```bash
cd backend && pip install -r requirements.lock && cd ..
DATABASE_URL=sqlite:///./vivaprep.db python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

---

## Tests & Evaluation

```bash
# Backend & lint
pytest backend/tests -v
ruff check backend && ruff format --check backend

# Manifest-backed functional suite & frontend build
python eval/scripts/run_functional.py
cd frontend && npm ci && npm run build

# Evaluation smoke pipeline (never fabricates missing human labels)
python eval/scripts/ingest_all.py --fixture
python eval/scripts/run_retrieval_eval.py --split dev
python eval/scripts/run_question_eval.py --limit 1 --project fixture
python eval/scripts/run_injection_eval.py --limit 1
python eval/scripts/run_perf.py --runs 1 --project fixture
python eval/scripts/make_results_md.py
```

### Verified Status
- **Backend Suite:** `68/68` tests passing (Python 3.11)
- **Functional Acceptance:** `13/13` cases passing (`eval/results/functional.json`), including `2/2` Playwright production-Compose browser journeys
- **Security Scan:** `21` commits scanned by Gitleaks with `0` leaked secrets
- **AI Evaluation:** Smoke-scale runs (`4` dev retrieval queries, `50` generated questions, `1` perf session at `$0.002527` equivalent cost, `1` injection case) are wired; held-out human-rated metrics remain `AWAITING_HUMAN_LABELS` (see [`docs/RESULTS.md`](./docs/RESULTS.md) and [`eval/README.md`](./eval/README.md)).

---

## Key Documentation

- [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md) · [`docs/DECISIONS.md`](./docs/DECISIONS.md) · [`docs/AI_INVENTORY.md`](./docs/AI_INVENTORY.md)
- [`docs/RESULTS.md`](./docs/RESULTS.md) · [`docs/DEMO_SCRIPT.md`](./docs/DEMO_SCRIPT.md) · [`docs/openapi.json`](./docs/openapi.json)
- [`submission_a4/`](./submission_a4/) — Assignment 4 paper, evaluation report, product docs, investor pitch, and viva prep
- [`submission_a3/`](./submission_a3/) — Assignment 3 proposal, supervisor approval, and baseline docs
