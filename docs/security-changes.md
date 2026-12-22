# Security Changes Log

Each entry records **why** a change was made, **where** it was made, and
**how** it works, so the reasoning can be explained in interviews.

## 1. Authenticate `DELETE /ingest/file`

### Why

The file-deletion endpoint had no authentication at all. Any anonymous
internet user could delete a policy document from `data/raw/` and trigger
a full re-embedding of the remaining documents. On a free-tier instance
(512 MB RAM) repeated calls are an easy denial-of-service, and data loss
silences the RAG knowledge base until the file is restored.

### Where

| File | Change |
|---|---|
| `backend/security.py` (new) | Added the reusable `require_admin_key` dependency |
| `backend/main.py` | Applied the dependency to `DELETE /ingest/file`; added an extension allowlist and a proper 404 |
| `frontend/app.js` | `delFile()` now asks for the admin key, sends it as `X-API-Key`, and confirms before deleting |
| `.env.example` | Documented the new `ADMIN_API_KEY` variable (placeholder only) |
| `render.yaml` | Declared `ADMIN_API_KEY` as a dashboard-managed secret |

### How

1. A strong random key is generated and stored only in the server
   environment (`ADMIN_API_KEY`) — never in code, never in `.env.example`.
2. `require_admin_key` fails **closed**: if `ADMIN_API_KEY` is unset the
   endpoint returns 503 instead of accepting a default secret.
3. The key travels in the `X-API-Key` header (not a `?key=` query parameter,
   which would leak into logs and browser history) and is compared with
   `hmac.compare_digest` to prevent timing attacks.
4. The admin key is kept separate from `MCP_API_KEY` (least privilege):
   leaking the agent's tool key must not grant file-deletion rights.
5. The frontend prompts for the key once per tab session
   (`sessionStorage`) and never hardcodes it, since frontend code is public.
6. Defense in depth inside the handler: `os.path.basename` blocks path
   traversal, and only `.md`/`.pdf` files under `data/raw/` can be deleted.

### Verification

- No header → 401, file untouched
- Wrong key → 401, file untouched
- Correct key with disallowed extension → 400
- Correct key with a missing file → 404
- Correct key → 200, file deleted, re-embed runs once
