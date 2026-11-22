# VivaPrep

VivaPrep is an evidence-grounded viva preparation system for implementation understanding. It ingests
a pinned Python repository and optional PDF report, indexes syntax-aware code units and call graphs,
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
python eval/scripts/ingest_all.py
python eval/scripts/run_retrieval_eval.py
python eval/scripts/run_scoring_eval.py
python eval/scripts/run_injection_eval.py
python eval/scripts/run_perf.py
python eval/scripts/make_results_md.py
```

Evaluation scripts fail loudly or write `NOT COMPUTED` when required repositories or human labels are
missing. They never invent metrics. Human tasks are listed in `HUMAN_TODO.md`.

## Environment

See `.env.example` for Groq model, rate limit, database, embedding, cache, and optional GitHub settings.
Never commit `.env` or API keys.

## Current Status

Phases 1-6 are implemented for local end-to-end use. Evaluation datasets and scripts are present; human
labels and real benchmark runs remain pending. Detailed progress is recorded in `PROGRESS.md`.
