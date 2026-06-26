"""Context assembler: token budget, citation numbering, metadata."""

from __future__ import annotations

import uuid

from app.retrieval.assembler import assemble_context
from app.retrieval.models import RetrievedChunk


def _chunk(content: str, tokens: int, *, page: int | None = None) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        filename="label.txt",
        content=content,
        token_count=tokens,
        page=page,
        section=None,
        score=0.0,
    )


def test_stops_at_token_budget() -> None:
    scored = [(_chunk("a", 80), 0.9), (_chunk("b", 80), 0.8), (_chunk("c", 80), 0.7)]
    context = assemble_context(scored, max_tokens=200)
    assert len(context.passages) == 2
    assert context.total_tokens == 160


def test_citations_are_sequential_from_one() -> None:
    scored = [(_chunk("a", 10), 0.9), (_chunk("b", 10), 0.8)]
    context = assemble_context(scored, max_tokens=1000)
    assert [p.citation for p in context.passages] == [1, 2]


def test_always_includes_at_least_one_passage() -> None:
    context = assemble_context([(_chunk("big", 5000), 0.9)], max_tokens=100)
    assert len(context.passages) == 1


def test_metadata_preserved() -> None:
    context = assemble_context([(_chunk("dose info", 10, page=3), 0.9)], max_tokens=100)
    passage = context.passages[0]
    assert passage.chunk.page == 3
    assert passage.chunk.filename == "label.txt"
