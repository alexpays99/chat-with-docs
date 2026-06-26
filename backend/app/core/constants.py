"""Project-wide constants that are not environment-specific.

Tunables that an operator might change live in :mod:`app.core.config` (env-driven).
Stable, code-level values live here so they are named in exactly one place.
"""

from __future__ import annotations

from typing import Final

# ── API metadata ──
API_TITLE: Final = "Chat With Your Docs API"
API_VERSION: Final = "0.1.0"
API_DESCRIPTION: Final = (
    "Hybrid-retrieval RAG over uploaded documents with grounded, cited answers."
)

# ── Health reporting ──
# Reusable status tokens so the health route and its response model never drift on string typos.
STATUS_OK: Final = "ok"
STATUS_ERROR: Final = "error"
STATUS_HEALTHY: Final = "healthy"
STATUS_DEGRADED: Final = "degraded"

# Postgres extension that backs vector similarity search; checked at startup and in /health.
PGVECTOR_EXTENSION: Final = "vector"
