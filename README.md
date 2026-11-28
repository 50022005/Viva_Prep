# VivaPrep

VivaPrep is an evidence-grounded viva preparation system for implementation understanding. It ingests
a pinned Python repository and optional PDF reports, indexes syntax-aware code units and call graphs,
generates adaptive viva questions, assesses answers against key points, and produces a session report.

## Quick Start

```bash
cp .env.example .env
# Add GROQ_API_KEY to .env for live LLM calls.
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend: http://localhost:8000
- API documentation: http://localhost:8000/docs

SQLite can be used for local backend tests:

```bash
DATABASE_URL=sqlite:///./vivaprep.db python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

## Tests

```bash
pytest backend/tests -v
ruff check backend
ruff format --check backend
cd frontend && npm ci && npm run build
```

## Evaluation

```bash
python eval/scripts/ingest_all.py --fixture
python eval/scripts/run_retrieval_eval.py --split dev
python eval/scripts/run_question_eval.py --limit 1 --project fixture
python eval/scripts/run_injection_eval.py --limit 1
python eval/scripts/run_perf.py --runs 1 --project fixture
python eval/scripts/make_results_md.py
```

See [`eval/README.md`](./eval/README.md) for full-run commands, rating workflows, and quota cautions.
Evaluation scripts fail loudly or write `NOT COMPUTED` when required repositories or human labels are
missing. They never invent metrics. Human tasks are listed in `HUMAN_TODO.md`.

## Environment

See `.env.example` for Groq model, rate limit, database, embedding, cache, and optional GitHub settings.
Never commit `.env` or API keys.

## Current Status

Phases 1-6 are implemented for local end-to-end use. The evaluation harness has fixture smoke results,
but full cross-repository runs and human labels remain pending; deployment and walkthrough tasks are
also outstanding. See [`docs/RESULTS.md`](./docs/RESULTS.md), [`PROGRESS.md`](./PROGRESS.md), and
[`HUMAN_TODO.md`](./HUMAN_TODO.md) for measured status and remaining work.
