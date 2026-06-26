"""Reciprocal Rank Fusion: combine ranked lists using rank only (scale-free)."""

from __future__ import annotations

from collections.abc import Sequence


def reciprocal_rank_fusion[T](
    ranked_lists: Sequence[Sequence[T]], *, k: int = 60
) -> list[tuple[T, float]]:
    """Fuse ranked lists into one ranking scored by sum of 1/(k + rank).

    RRF needs only positions, so it merges incomparable scorers (cosine vs. ts_rank) cleanly.
    Returns (item, score) pairs sorted by descending fused score.
    """
    scores: dict[T, float] = {}
    for ranked in ranked_lists:
        for rank, item in enumerate(ranked, start=1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
