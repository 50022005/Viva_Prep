# VivaPrep

VivaPrep is an evidence-grounded viva preparation system for implementation understanding. It ingests a pinned Python GitHub repository and optional PDF report, indexes syntax-aware code units and call graphs, generates adaptive viva questions, assesses answers against key points, and produces session reports and revision plans.

- **Track:** Pure Product | **Commit:** `fe4c5be`
- **Deployed URL:** https://vivaprep-frontend.vercel.app/ (API: https://vivaprep-production.up.railway.app/)

## Quick Start (Docker)
```bash
cp .env.example .env
# Add GROQ_API_KEY to .env for live LLM calls
docker compose up --build
```
- Frontend: `http://localhost:3000` | Backend: `http://localhost:8000` | Docs: `http://localhost:8000/docs`

## Tests & Evaluations
```bash
pytest backend/tests -v
python eval/scripts/run_functional.py
python eval/scripts/ingest_all.py --fixture
python eval/scripts/run_retrieval_eval.py --split dev
python eval/scripts/make_results_md.py
```

## Current Status
- **Verified:** 68/68 backend tests, 13/13 functional cases, 2/2 Playwright production-Compose journeys, 21 commits Gitleaks clean.
- **Open:** Public cloud deployment, two-rater blind human evaluation labels, and JS/TS scope decision.

