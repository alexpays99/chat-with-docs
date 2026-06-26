"""Vector similarity search over chunk embeddings (pgvector cosine, HNSW index)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Chunk, Document
from app.retrieval.models import RetrievedChunk, to_retrieved_chunk


async def vector_search(
    session: AsyncSession, query_embedding: list[float], limit: int
) -> list[RetrievedChunk]:
    distance = Chunk.embedding.cosine_distance(query_embedding).label("distance")
    stmt = (
        select(Chunk, Document.filename, distance)
        .join(Document, Document.id == Chunk.document_id)
        .order_by(distance)
        .limit(limit)
    )
    rows = (await session.execute(stmt)).all()
    # pgvector cosine distance = 1 - cosine similarity.
    return [to_retrieved_chunk(chunk, filename, 1.0 - dist) for chunk, filename, dist in rows]
