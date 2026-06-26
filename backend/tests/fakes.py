"""Deterministic, offline test doubles (no tiktoken download, no network)."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import Any

from app.core.constants import EMBEDDING_DIM
from app.retrieval.models import AssembledContext, Passage, RetrievedChunk


class WhitespaceTokenizer:
    """Whitespace = 1 token; satisfies the chunking Tokenizer protocol without tiktoken."""

    def count(self, text: str) -> int:
        return len(text.split())

    def tail(self, text: str, n: int) -> str:
        words = text.split()
        return " ".join(words[-n:]) if n > 0 else ""

    def split_by_tokens(self, text: str, size: int) -> list[str]:
        words = text.split()
        size = max(1, size)
        return [" ".join(words[i : i + size]) for i in range(0, len(words), size)] or [text]


class _FakeEmbeddings:
    def __init__(self, dim: int, calls: list[list[str]], reverse: bool) -> None:
        self._dim = dim
        self._calls = calls
        self._reverse = reverse

    async def create(self, *, model: str, input: list[str]) -> Any:
        self._calls.append(list(input))
        data = [
            SimpleNamespace(index=i, embedding=[float(i)] * self._dim) for i in range(len(input))
        ]
        if self._reverse:  # client must re-sort by index
            data.reverse()
        return SimpleNamespace(data=data)


class FakeOpenAIClient:
    """Stand-in for AsyncOpenAI exposing only `.embeddings.create`."""

    def __init__(self, dim: int = EMBEDDING_DIM, reverse: bool = False) -> None:
        self.calls: list[list[str]] = []
        self.embeddings = _FakeEmbeddings(dim, self.calls, reverse)


class StubEmbeddingClient:
    """Returns a fixed query embedding; used to drive vector retrieval deterministically."""

    def __init__(self, vector: list[float]) -> None:
        self._vector = vector

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._vector for _ in texts]


def unit_vector(index: int, dim: int = EMBEDDING_DIM) -> list[float]:
    vector = [0.0] * dim
    vector[index] = 1.0
    return vector


def make_passage(
    citation: int,
    content: str = "text",
    *,
    filename: str = "doc.txt",
    page: int | None = None,
    section: str | None = None,
) -> Passage:
    chunk = RetrievedChunk(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        filename=filename,
        content=content,
        token_count=len(content.split()),
        page=page,
        section=section,
        score=0.5,
    )
    return Passage(citation=citation, score=0.5, chunk=chunk)


def make_context(passages: list[Passage]) -> AssembledContext:
    return AssembledContext(
        passages=passages, total_tokens=sum(p.chunk.token_count for p in passages)
    )


class StubRetrievalService:
    def __init__(self, context: AssembledContext) -> None:
        self._context = context

    async def retrieve(self, query: str) -> AssembledContext:
        return self._context


class StubGenerationClient:
    """Yields preset deltas; records whether it was called (to assert the IDK short-circuit)."""

    def __init__(self, deltas: list[str]) -> None:
        self._deltas = deltas
        self.called = False

    async def stream(self, *, system: str, user: str, on_usage: Any = None) -> AsyncIterator[str]:
        self.called = True
        for delta in self._deltas:
            yield delta
