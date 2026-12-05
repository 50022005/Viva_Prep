# VivaPrep API Guide

**Schema Source:** `docs/openapi.json` (re-export from live host via `python scripts/export_openapi.py https://<backend-host>`).
**Interactive Reference:** Open [api_reference.html](./api_reference.html) in any browser.

## 1. Authentication
- Register: `POST /auth/register` (`email`, `password`)
- Login: `POST /auth/login` -> returns `access_token` (Bearer JWT).
- Include `Authorization: Bearer <token>` on all `/projects`, `/sessions`, and `/results` requests.
- Admin endpoints (`/admin/observability`, `/admin/review-queue`) require `ADMIN_TOKEN`.

## 2. Error Format & Limits
- Validation errors: HTTP `422` (e.g., non-GitHub URL).
- Oversized report PDF (> `MAX_REPORT_SIZE_BYTES`, default 10 MB): HTTP `413`.
- Unauthorized / cross-user access: HTTP `401` / `403` / `404`.
- Expired timed session answer: HTTP `409`.

## 3. Typical Workflow (`curl`)

```bash
# 1. Health check
curl -s http://localhost:8000/health

# 2. Register & login
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"student@example.com","password":"StrongPassword123!"}' | jq -r .access_token)

# 3. Create project (pinned public GitHub repo)
curl -s -X POST http://localhost:8000/projects \
  -H "Authorization: Bearer $TOKEN" \
  -F "repo_url=https://github.com/owner/repo" \
  -F "commit_sha=HEAD"

# 4. Start viva session & submit answer
curl -s -X POST http://localhost:8000/sessions \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"project_id":"<project_id>","difficulty":"intermediate","topic_limit":5}'
```

