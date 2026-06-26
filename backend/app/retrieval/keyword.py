"""Keyword search over chunks using Postgres full-text search (GIN index)."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import FTS_LANGUAGE
from app.db.models import Chunk, Document
from app.retrieval.models import RetrievedChunk, to_retrieved_chunk


async def keyword_search(session: AsyncSession, query: str, limit: int) -> list[RetrievedChunk]:
    # websearch_to_tsquery accepts raw user input safely (quotes, OR, -negation).
    tsquery = func.websearch_to_tsquery(FTS_LANGUAGE, query)
    rank = func.ts_rank_cd(Chunk.content_tsv, tsquery).label("rank")
    stmt = (
        select(Chunk, Document.filename, rank)
        .join(Document, Document.id == Chunk.document_id)
        .where(Chunk.content_tsv.op("@@")(tsquery))
        .order_by(rank.desc())
        .limit(limit)
    )
    rows = (await session.execute(stmt)).all()
    return [to_retrieved_chunk(chunk, filename, float(rank)) for chunk, filename, rank in rows]
