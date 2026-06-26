"""Reciprocal Rank Fusion ranking behavior."""

from __future__ import annotations

from app.retrieval.fusion import reciprocal_rank_fusion


def test_item_ranked_high_in_both_lists_wins() -> None:
    vector = ["a", "b", "c"]
    keyword = ["b", "a", "d"]
    fused = reciprocal_rank_fusion([vector, keyword], k=60)
    ranked = [item for item, _ in fused]
    # "a" (ranks 1,2) and "b" (ranks 2,1) outrank items appearing in only one list.
    assert set(ranked[:2]) == {"a", "b"}
    assert ranked.index("c") > 1
    assert ranked.index("d") > 1


def test_score_matches_rrf_formula() -> None:
    fused = dict(reciprocal_rank_fusion([["x", "y"]], k=60))
    assert fused["x"] == 1.0 / 61
    assert fused["y"] == 1.0 / 62


def test_presence_in_two_lists_beats_single_list_top() -> None:
    fused = dict(reciprocal_rank_fusion([["a", "z"], ["a"]], k=60))
    # "a" appears in both lists, so its summed score exceeds any single-list item.
    assert fused["a"] > fused["z"]


def test_empty_input_returns_empty() -> None:
    assert reciprocal_rank_fusion([[], []], k=60) == []
