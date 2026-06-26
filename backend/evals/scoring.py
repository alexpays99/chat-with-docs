"""Pure scoring logic for the eval harness (no I/O, unit-tested)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GoldenItem:
    id: str
    question: str
    expect_grounded: bool
    expect_keywords: tuple[str, ...] = ()
    expect_source_contains: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> GoldenItem:
        return cls(
            id=str(data["id"]),
            question=str(data["question"]),
            expect_grounded=bool(data["expect_grounded"]),
            expect_keywords=tuple(str(k) for k in data.get("expect_keywords", [])),  # type: ignore[union-attr]
            expect_source_contains=(
                str(data["expect_source_contains"])
                if data.get("expect_source_contains") is not None
                else None
            ),
        )


@dataclass(frozen=True, slots=True)
class QueryResult:
    answer: str
    grounded: bool
    invalid_citations: tuple[int, ...]
    source_texts: tuple[str, ...]
    latency_ms: float


@dataclass(frozen=True, slots=True)
class ItemScore:
    id: str
    grounded_correct: bool
    retrieval_hit: bool | None  # None when the item specifies no expected source
    relevant: bool
    citations_valid: bool
    latency_ms: float


def score_item(item: GoldenItem, result: QueryResult) -> ItemScore:
    grounded_correct = result.grounded == item.expect_grounded

    retrieval_hit: bool | None = None
    if item.expect_source_contains is not None:
        needle = item.expect_source_contains.lower()
        retrieval_hit = any(needle in text.lower() for text in result.source_texts)

    if item.expect_grounded:
        answer = result.answer.lower()
        relevant = all(kw.lower() in answer for kw in item.expect_keywords)
    else:
        # Out-of-corpus: the right behaviour is to abstain (not grounded).
        relevant = not result.grounded

    return ItemScore(
        id=item.id,
        grounded_correct=grounded_correct,
        retrieval_hit=retrieval_hit,
        relevant=relevant,
        citations_valid=len(result.invalid_citations) == 0,
        latency_ms=result.latency_ms,
    )


def _rate(values: list[bool]) -> float:
    return round(100 * sum(values) / len(values), 1) if values else 0.0


def summarize(scores: list[ItemScore]) -> dict[str, float]:
    """Aggregate scores into percentages (and average latency)."""
    return {
        "grounding_accuracy": _rate([s.grounded_correct for s in scores]),
        "retrieval_hit_rate": _rate(
            [s.retrieval_hit for s in scores if s.retrieval_hit is not None]
        ),
        "answer_relevance": _rate([s.relevant for s in scores]),
        "citation_validity": _rate([s.citations_valid for s in scores]),
        "avg_latency_ms": round(sum(s.latency_ms for s in scores) / len(scores), 1)
        if scores
        else 0.0,
    }
