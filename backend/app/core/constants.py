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

# ── Embeddings / vectors ──
EMBEDDING_DIM: Final = 1536  # text-embedding-3-small; fixed by the DB column (migration to change)
EMBEDDING_ENCODING: Final = "cl100k_base"  # tiktoken encoding for token counting

# ── Full-text search ──
FTS_LANGUAGE: Final = "english"

# ── HNSW index build parameters (pgvector) ──
HNSW_M: Final = 16
HNSW_EF_CONSTRUCTION: Final = 64

# ── Chunking ──
# Recursive separators, widest boundary first; "" forces a hard token split.
RECURSIVE_SEPARATORS: Final = ("\n\n", "\n", ". ", " ", "")

# ── Uploads ──
SUPPORTED_EXTENSIONS: Final = (".pdf", ".txt", ".md", ".markdown")

# ── Generation ──
# Exact phrase the model must use when the answer is not in the retrieved context.
IDK_RESPONSE: Final = "I don't know based on the provided documents."

# ── Cost ──
TOKENS_PER_MILLION: Final = 1_000_000  # settings prices are quoted per 1M tokens
