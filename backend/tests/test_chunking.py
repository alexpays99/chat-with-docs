"""Chunking: budgets, overlap, metadata, and boundary cases."""

from __future__ import annotations

from itertools import pairwise

from app.ingestion.chunking import chunk_segments
from app.ingestion.loaders import Segment

from tests.fakes import WhitespaceTokenizer

TOK = WhitespaceTokenizer()


def _words(n: int) -> str:
    return " ".join(f"w{i}" for i in range(n))


def test_respects_max_tokens() -> None:
    chunks = chunk_segments(
        [Segment(text=_words(50))], tokenizer=TOK, max_tokens=10, overlap_tokens=3
    )
    assert len(chunks) > 1
    assert all(c.token_count <= 10 for c in chunks)


def test_consecutive_chunks_share_overlap() -> None:
    chunks = chunk_segments(
        [Segment(text=_words(50))], tokenizer=TOK, max_tokens=10, overlap_tokens=3
    )
    for previous, nxt in pairwise(chunks):
        overlap = TOK.tail(previous.content, 3)
        assert nxt.content.startswith(overlap)


def test_chunk_index_is_sequential() -> None:
    chunks = chunk_segments(
        [Segment(text=_words(40))], tokenizer=TOK, max_tokens=8, overlap_tokens=2
    )
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))


def test_metadata_carried_and_segments_not_merged() -> None:
    segments = [
        Segment(text=_words(3), page=1, section="Intro"),
        Segment(text=_words(3), page=2, section="Dosage"),
    ]
    chunks = chunk_segments(segments, tokenizer=TOK, max_tokens=100, overlap_tokens=10)
    # Small segments stay separate (no cross-segment merge), preserving page/section.
    assert len(chunks) == 2
    assert (chunks[0].page, chunks[0].section) == (1, "Intro")
    assert (chunks[1].page, chunks[1].section) == (2, "Dosage")


def test_short_text_is_single_chunk() -> None:
    chunks = chunk_segments(
        [Segment(text=_words(5))], tokenizer=TOK, max_tokens=100, overlap_tokens=10
    )
    assert len(chunks) == 1
    assert chunks[0].chunk_index == 0


def test_empty_text_yields_no_chunks() -> None:
    assert (
        chunk_segments([Segment(text="   ")], tokenizer=TOK, max_tokens=10, overlap_tokens=2) == []
    )
