"""Internal value objects passed between retrieval stages."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from app.db.models import Chunk


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    filename: str
    content: str
    token_count: int
    page: int | None
    section: str | None
    score: float  # retriever-specific (cosine similarity or ts_rank), for inspection


@dataclass(frozen=True, slots=True)
class Passage:
    citation: int  # 1-based citation marker used in the prompt and UI
    score: float  # fused RRF score
    chunk: RetrievedChunk


@dataclass(frozen=True, slots=True)
class AssembledContext:
    passages: list[Passage]
    total_tokens: int


def to_retrieved_chunk(chunk: Chunk, filename: str, score: float) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk.id,
        document_id=chunk.document_id,
        filename=filename,
        content=chunk.content,
        token_count=chunk.token_count,
        page=chunk.page,
        section=chunk.section,
        score=score,
    )
