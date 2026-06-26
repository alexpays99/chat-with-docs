"""Citation validation."""

from __future__ import annotations

from app.generation.citations import validate_citations


def test_all_citations_valid() -> None:
    result = validate_citations("Aspirin reduces fever [1] and pain [2].", source_count=2)
    assert result.valid == [1, 2]
    assert result.invalid == []
    assert result.grounded is True


def test_out_of_range_citation_is_invalid() -> None:
    result = validate_citations("See [3].", source_count=2)
    assert result.invalid == [3]
    assert result.grounded is False


def test_no_citations_is_not_grounded() -> None:
    result = validate_citations("I don't know based on the provided documents.", source_count=2)
    assert result.cited == []
    assert result.grounded is False


def test_mixed_valid_and_invalid_not_grounded() -> None:
    result = validate_citations("From [1] and [5].", source_count=2)
    assert result.valid == [1]
    assert result.invalid == [5]
    assert result.grounded is False
