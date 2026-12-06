# VivaPrep — User Guide & Deployment Runbook

## Part A: Student User Guide

1. **Create Account & Project:** Register/log in on the frontend (`https://vivaprep-frontend.vercel.app/` or `http://localhost:3000`), paste a public Python GitHub URL (or save a fine-grained `Contents: Read-only` token for private repos), and optionally upload a PDF report (<= 10 MB).
   ![Project Ready State](../screenshots/01_ingest_ready.png)
2. **Inspect Code, Question Bank & Report Conflicts:** Open the project dashboard to view indexed functions, call-graph edges, question-bank filters, and `/analyze-report` claim statuses (`supported` vs. `contradicted`).
   ![Question Bank & Project Dashboard](../screenshots/02_question_bank.png)
3. **Standard Adaptive Viva:** Choose difficulty and focus categories, answer questions, and review key-point marks with exact code quotes. Flag questionable feedback using **Flag for Review**.
   ![Viva Configuration](../screenshots/03_viva_config.png)
   ![Active Viva Session](../screenshots/04_viva_session.png)
4. **Explain Mode & Mutation Debugging:** Pick any indexed function for caller/callee-grounded explanation, or solve an in-memory mutation challenge (comparison flip, range bound, arg swap, guard removal).
   ![Mutation Debugging Challenge](../screenshots/05_mutation_debugging.png)
5. **Timed Mock Viva, Question Bank, Progress & Versions:** Practice under server-enforced timers, filter past questions, view revision plans, and compare two pinned commits.

### Troubleshooting
- **422 Invalid Repo URL:** Ensure the URL is a valid `https://github.com/...` repository.
- **413 Payload Too Large:** Reduce PDF report size below `MAX_REPORT_SIZE_BYTES` (10 MB).
- **`needs_review` badge:** Indicates LLM quote check or provider failed; deterministic fallback protected your session.

---

## Part B: Deployment Runbook

### 1. Environment Variables (`.env.example`)
| Variable | Purpose | Production Note |
|---|---|---|
| `ENVIRONMENT` | `development` / `production` | Set `production` |
| `DATABASE_URL` | PostgreSQL + `pgvector` DSN | Required in prod |
| `JWT_SECRET` | Bearer token signing key | >= 32 random chars |
| `ADMIN_TOKEN` | Protects `/admin/*` | Strong random token |
| `CORS_ORIGINS` | Allowed frontend origins | Exact deployed URL |
| `GROQ_API_KEY` | Groq LLM API key | Never commit |
| `LLM_MODEL` / `LLM_MODEL_SMALL` | `openai/gpt-oss-120b` / `qwen/qwen3.8-27b` | Monitor Groq RPM/TPM |
| `GITHUB_TOKEN_ENCRYPTION_KEY` | Fernet key for user tokens | Back up securely |

### 2. Local Production Compose
```bash
cp .env.example .env
docker compose -f docker-compose.prod.yml up --build -d
curl -s http://localhost:8000/health
```

### 3. Cloud Deployment (Railway + Vercel)
- **Backend + DB (Railway):** Provision PostgreSQL 16 with `pgvector`, deploy `backend/Dockerfile` (`deploy/railway.toml`), set env vars above, verify `/health`.
- **Frontend (Vercel):** Deploy `frontend/` (`deploy/vercel.json`) with `NEXT_PUBLIC_API_URL` pointing to Railway backend.
- **Post-Deploy Smoke:**
  ```bash
  python scripts/smoke_deployed.py --base-url https://<backend-host> --repo-url https://github.com/<small-python-repo>
  python scripts/export_openapi.py https://<backend-host>
  ```

### 4. Operations: Monitoring, Backups, Rollback, Key Rotation & Deletion
- **Monitoring:** Visit `/admin/observability` (requires `ADMIN_TOKEN`) for per-purpose latency, cost, errors, and fallback rates.
- **Backups & Restore:** Use `pg_dump` / Railway automated snapshots on PostgreSQL; test restore in staging.
- **Rollback:** Redeploy previous container tag/commit in Railway/Vercel.
- **Key Rotation:** Rotate `JWT_SECRET` (invalidates active sessions) or `ADMIN_TOKEN` via provider env vars; keep `GITHUB_TOKEN_ENCRYPTION_KEY` stable or re-encrypt `user_github_credential`.
- **Data Deletion:** `DELETE /projects/{id}` cascades all units, edges, chunks, claims, sessions, questions, and turns.
- **Known Provider Limits:** `qwen/qwen3.8-27b` hit HTTP 429 on bulk comparison; respect `GROQ_RPM_LIMIT` and `GROQ_CONCURRENCY`.

