"""Token-based, structure-aware recursive chunking.

Each segment is chunked independently so a chunk never spans pages/sections (keeps citations
exact). Within a segment, text is split on a recursive separator hierarchy into atoms that fit
the budget, packed greedily, then given a token overlap with the previous chunk.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import pairwise
from typing import Protocol

import tiktoken

from app.core.constants import EMBEDDING_ENCODING, RECURSIVE_SEPARATORS
from app.ingestion.loaders import Segment


class Tokenizer(Protocol):
    def count(self, text: str) -> int: ...
    def tail(self, text: str, n: int) -> str: ...
    def split_by_tokens(self, text: str, size: int) -> list[str]: ...


class TiktokenTokenizer:
    def __init__(self, encoding_name: str = EMBEDDING_ENCODING) -> None:
        self._enc = tiktoken.get_encoding(encoding_name)

    def count(self, text: str) -> int:
        return len(self._enc.encode(text))

    def tail(self, text: str, n: int) -> str:
        if n <= 0:
            return ""
        return self._enc.decode(self._enc.encode(text)[-n:])

    def split_by_tokens(self, text: str, size: int) -> list[str]:
        tokens = self._enc.encode(text)
        return [self._enc.decode(tokens[i : i + size]) for i in range(0, len(tokens), size)]


@lru_cache
def get_tokenizer() -> Tokenizer:
    return TiktokenTokenizer()


@dataclass(frozen=True, slots=True)
class Chunk:
    content: str
    token_count: int
    chunk_index: int
    page: int | None
    section: str | None


def chunk_segments(
    segments: list[Segment],
    *,
    tokenizer: Tokenizer,
    max_tokens: int,
    overlap_tokens: int,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    for segment in segments:
        for content in _chunk_text(segment.text, tokenizer, max_tokens, overlap_tokens):
            chunks.append(
                Chunk(
                    content=content,
                    token_count=tokenizer.count(content),
                    chunk_index=len(chunks),
                    page=segment.page,
                    section=segment.section,
                )
            )
    return chunks


def _chunk_text(text: str, tokenizer: Tokenizer, max_tokens: int, overlap_tokens: int) -> list[str]:
    text = text.strip()
    if not text:
        return []
    atoms = _split_recursive(text, tokenizer, max_tokens, RECURSIVE_SEPARATORS)
    return _pack(atoms, tokenizer, max_tokens, overlap_tokens)


def _split_recursive(
    text: str, tokenizer: Tokenizer, max_tokens: int, separators: tuple[str, ...]
) -> list[str]:
    if tokenizer.count(text) <= max_tokens:
        return [text]
    for index, separator in enumerate(separators):
        if separator == "":
            return tokenizer.split_by_tokens(text, max_tokens)
        if separator in text:
            atoms: list[str] = []
            for part in _split_keeping_sentences(text, separator):
                if not part.strip():
                    continue
                if tokenizer.count(part) <= max_tokens:
                    atoms.append(part)
                else:
                    atoms.extend(
                        _split_recursive(part, tokenizer, max_tokens, separators[index + 1 :])
                    )
            return atoms
    return tokenizer.split_by_tokens(text, max_tokens)


def _split_keeping_sentences(text: str, separator: str) -> list[str]:
    parts = text.split(separator)
    if separator == ". ":  # keep the period that ends each sentence
        return [p + "." for p in parts[:-1]] + [parts[-1]]
    return parts


def _pack(
    atoms: list[str], tokenizer: Tokenizer, max_tokens: int, overlap_tokens: int
) -> list[str]:
    # Pack to (max - overlap) so the prepended overlap keeps each chunk within max_tokens.
    budget = max(1, max_tokens - overlap_tokens)
    base: list[str] = []
    current = ""
    for atom in atoms:
        candidate = f"{current} {atom}".strip() if current else atom
        if current and tokenizer.count(candidate) > budget:
            base.append(current)
            current = atom
        else:
            current = candidate
    if current.strip():
        base.append(current)

    if overlap_tokens <= 0 or len(base) <= 1:
        return base

    result = [base[0]]
    for previous, chunk in pairwise(base):
        merged = f"{tokenizer.tail(previous, overlap_tokens)} {chunk}".strip()
        result.append(merged if tokenizer.count(merged) <= max_tokens else chunk)
    return result
