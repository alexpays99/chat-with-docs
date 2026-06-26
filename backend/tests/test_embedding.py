"""Embedding client: batching, order, dimension validation, error wrapping."""

from __future__ import annotations

import pytest
from app.core.constants import EMBEDDING_DIM
from app.core.exceptions import ExternalServiceError
from app.ingestion.embedding import EmbeddingClient

from tests.fakes import FakeOpenAIClient


async def test_batches_and_preserves_count() -> None:
    fake = FakeOpenAIClient()
    client = EmbeddingClient(fake, model="m", batch_size=2)  # type: ignore[arg-type]
    vectors = await client.embed_texts([f"t{i}" for i in range(5)])
    assert len(vectors) == 5
    assert [len(call) for call in fake.calls] == [2, 2, 1]
    assert all(len(v) == EMBEDDING_DIM for v in vectors)


async def test_reorders_by_index() -> None:
    fake = FakeOpenAIClient(reverse=True)  # SDK returns data out of order
    client = EmbeddingClient(fake, model="m", batch_size=10)  # type: ignore[arg-type]
    vectors = await client.embed_texts(["a", "b", "c"])
    assert [v[0] for v in vectors] == [0.0, 1.0, 2.0]


async def test_dimension_mismatch_raises() -> None:
    client = EmbeddingClient(FakeOpenAIClient(dim=8), model="m", batch_size=10)  # type: ignore[arg-type]
    with pytest.raises(ExternalServiceError):
        await client.embed_texts(["x"])
