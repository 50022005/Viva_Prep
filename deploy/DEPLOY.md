# Deployment Preparation

## Environment table

| Variable | Required | Purpose |
|---|---:|---|
| `DATABASE_URL` | Yes | Managed PostgreSQL with pgvector, `postgresql+psycopg://...` |
| `GROQ_API_KEY` | For live AI | Provider credential; never put it in source control |
| `JWT_SECRET` | Yes | At least 32 random characters used to sign access tokens |
| `ADMIN_TOKEN` | Yes | Long random token for observability and feedback review administration |
| `GITHUB_TOKEN_ENCRYPTION_KEY` | For private repos | Fernet key used to encrypt per-user GitHub tokens at rest; generate with `python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'` |
| `LLM_MODEL` / `LLM_MODEL_SMALL` | No | Primary and comparison model IDs |
| `CORS_ORIGINS` | Yes | Comma-separated exact HTTPS frontend origins |
| `NEXT_PUBLIC_API_URL` | Yes | Public HTTPS backend URL for frontend build/runtime |
| `BACKEND_IMAGE` / `FRONTEND_IMAGE` | Compose deployment | Published GHCR image names |

## Steps

1. Create a managed PostgreSQL database with the `vector` extension available and TLS enabled.
2. Deploy the backend image from `docker-compose.prod.yml` or the Railway configuration. Set its variables, public HTTPS domain, and health check `/health`.
3. Deploy `frontend/` to Vercel using `deploy/vercel.json`; set `NEXT_PUBLIC_API_URL` to the backend HTTPS origin and rebuild.
4. Set the backend CORS allow-list to the exact Vercel origin. Do not use `*` in production.
5. Configure GitHub secrets for any provider deployment automation. GHCR publishing uses the repository `GITHUB_TOKEN`; provider-specific project IDs and tokens are still human setup.
6. For private repository support, set `GITHUB_TOKEN_ENCRYPTION_KEY` to a securely backed-up Fernet key. Users must supply a fine-grained GitHub token limited to the repository with Contents permission set to Read-only; tokens are encrypted in the database and never returned by the API.
7. Point `VIVAPREP_SMOKE_REPO_URL` at a small public Python repository (or use `--repo-url`) and run `python scripts/smoke_deployed.py https://<backend-host>`. The smoke creates a random disposable account, indexes the repository, creates a one-question session, submits one answer, and deletes the project. The disposable account remains in the database and can be removed by the operator after the run.

## HTTPS, CORS, backup and restore

Terminate HTTPS at Vercel/Railway or a TLS reverse proxy. Only allow the deployed frontend origin. Use managed database automated backups where available. For a self-managed PostgreSQL host, create a backup with `pg_dump --format=custom "$DATABASE_URL" > vivaprep.dump` and restore with `pg_restore --clean --if-exists --dbname "$DATABASE_URL" vivaprep.dump`. Protect both the URL and dump as secrets.

## Current deployment gate

Deployment credentials and public URLs are human setup. Do not mark the deployment or smoke gate passed until a human deploys and the smoke script completes against the public URL.
