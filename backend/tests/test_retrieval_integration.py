"""Integration: hybrid retrieval against a real Postgres (pgvector + FTS).

Runs only when TEST_DATABASE_URL is set (see conftest.pg_session). All writes are rolled back.
"""

from __future__ import annotations

import uuid

from app.core.config import Settings
from app.db.models import Chunk, Document, DocumentStatus
from app.retrieval.keyword import keyword_search
from app.retrieval.service import RetrievalService
from app.retrieval.vector import vector_search
from sqlalchemy.ext.asyncio import AsyncSession

from tests.fakes import StubEmbeddingClient, unit_vector

CONTENTS = [
    "aspirin reduces fever and relieves mild pain",
    "ibuprofen dosage guidance for adults",
    "store the medication at room temperature",
]


async def _seed(session: AsyncSession) -> Document:
    document = Document(
        filename="aspirin_label.txt",
        content_type="text/plain",
        byte_size=len("".join(CONTENTS)),
        sha256=uuid.uuid4().hex + uuid.uuid4().hex,  # 64 hex chars, unique per run
        status=DocumentStatus.READY.value,
        chunk_count=len(CONTENTS),
        chunks=[
            Chunk(
                chunk_index=i,
                content=content,
                token_count=len(content.split()),
                page=None,
                section=None,
                embedding=unit_vector(i),
            )
            for i, content in enumerate(CONTENTS)
        ],
    )
    session.add(document)
    await session.flush()
    return document


async def test_vector_search_returns_nearest(pg_session: AsyncSession) -> None:
    await _seed(pg_session)
    results = await vector_search(pg_session, unit_vector(0), limit=3)
    assert results[0].content == CONTENTS[0]


async def test_keyword_search_matches_term(pg_session: AsyncSession) -> None:
    await _seed(pg_session)
    results = await keyword_search(pg_session, "aspirin", limit=3)
    assert [r.content for r in results] == [CONTENTS[0]]


async def test_hybrid_retrieve_assembles_cited_context(pg_session: AsyncSession) -> None:
    await _seed(pg_session)
    service = RetrievalService(pg_session, StubEmbeddingClient(unit_vector(0)), Settings())
    context = await service.retrieve("aspirin")
    assert context.passages
    top = context.passages[0]
    assert top.citation == 1
    assert top.chunk.filename == "aspirin_label.txt"
    assert "aspirin" in top.chunk.content
