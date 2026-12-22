"""Admin authentication helpers.

Why this exists:
    Admin endpoints (file deletion, re-ingestion) are destructive and
    expensive. They must not be callable by anonymous internet users.

Design decisions:
    - The key is read from the ADMIN_API_KEY environment variable.
    - Fail closed: if no key is configured, the endpoint is disabled (503)
      instead of falling back to a publicly known default secret.
    - The key is sent in the X-API-Key header, never in a query string
      (URLs leak into logs, browser history, and analytics).
    - hmac.compare_digest is used to avoid timing attacks on the comparison.
"""

import hmac
import os

from fastapi import Header, HTTPException


def require_admin_key(x_api_key: str | None = Header(default=None)) -> bool:
    expected = os.getenv("ADMIN_API_KEY", "").strip()
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Admin operations are not configured on this server",
        )
    if not x_api_key or not hmac.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")
    return True
