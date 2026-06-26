"""Assemble fused chunks into a citation-numbered context within a token budget."""

from __future__ import annotations

from app.retrieval.models import AssembledContext, Passage, RetrievedChunk


def assemble_context(
    scored_chunks: list[tuple[RetrievedChunk, float]], *, max_tokens: int
) -> AssembledContext:
    """Greedily pack passages in fused order until the token budget is reached.

    Always includes at least one passage (so a single over-budget chunk still answers).
    """
    passages: list[Passage] = []
    used = 0
    for chunk, score in scored_chunks:
        if passages and used + chunk.token_count > max_tokens:
            break
        passages.append(Passage(citation=len(passages) + 1, score=score, chunk=chunk))
        used += chunk.token_count
    return AssembledContext(passages=passages, total_tokens=used)
