# Deployment Preparation

## Environment table

| Variable | Required | Purpose |
|---|---:|---|
| `DATABASE_URL` | Yes | Managed PostgreSQL with pgvector, `postgresql+psycopg://...` |
| `GROQ_API_KEY` | For live AI | Provider credential; never put it in source control |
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
6. Run `python scripts/smoke_deployed.py https://<backend-host>` after the authentication and ownership endpoints are implemented. The current app has no user-registration endpoint, so the end-to-end smoke runner intentionally reports that gate as blocked.

## HTTPS, CORS, backup and restore

Terminate HTTPS at Vercel/Railway or a TLS reverse proxy. Only allow the deployed frontend origin. Use managed database automated backups where available. For a self-managed PostgreSQL host, create a backup with `pg_dump --format=custom "$DATABASE_URL" > vivaprep.dump` and restore with `pg_restore --clean --if-exists --dbname "$DATABASE_URL" vivaprep.dump`. Protect both the URL and dump as secrets.

## Current deployment gate

Deployment credentials, public URLs, and user registration/authentication are absent. Do not mark the deployment or smoke gate passed until a human deploys and the smoke script completes against the public URL.
