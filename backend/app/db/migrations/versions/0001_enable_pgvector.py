"""enable pgvector extension

Establishes the prerequisite for vector similarity search. Document/chunk tables and their
HNSW + FTS GIN indexes are added in the Milestone 1 migration, which depends on this one.

Revision ID: 0001_enable_pgvector
Revises:
Create Date: 2026-06-26 00:00:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0001_enable_pgvector"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # IF NOT EXISTS keeps this idempotent even if the image preinstalled the extension.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")


def downgrade() -> None:
    op.execute("DROP EXTENSION IF EXISTS vector")
