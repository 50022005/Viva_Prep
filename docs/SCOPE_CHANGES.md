# Scope Changes

No supervisor-approved scope changes are recorded yet. The following items are proposed deferrals and require supervisor agreement before they can be treated as approved:

| Item | Proposed status | Evidence | Team action |
|---|---|---|---|
| JavaScript/TypeScript parsing | Defer if Python-only acceptance criteria are met | Current parser and all indexed fixtures are Python AST based; no JS/TS retrieval result exists | Ask supervisor and retain reply in submission inputs |
| Full human-rated evaluation | Pending, not dropped | `eval/results/*summary.json` explicitly reports awaiting human labels; 100 question candidates exist, but no ratings | Two independent raters must complete sheets |
| Public deployment | Pending human credentials | No public URL or deployment secrets are present | Team deploys and runs `scripts/smoke_deployed.py` |

No change to the approved core product is claimed as accepted by this file.
