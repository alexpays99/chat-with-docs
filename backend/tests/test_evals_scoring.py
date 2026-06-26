"""Eval scoring logic."""

from __future__ import annotations

from evals.scoring import GoldenItem, QueryResult, score_item, summarize


def _result(**kwargs: object) -> QueryResult:
    base = {
        "answer": "",
        "grounded": True,
        "invalid_citations": (),
        "source_texts": (),
        "latency_ms": 100.0,
    }
    base.update(kwargs)
    return QueryResult(**base)  # type: ignore[arg-type]


def test_grounded_item_scored_correct() -> None:
    item = GoldenItem(
        id="x",
        question="What is aspirin used for?",
        expect_grounded=True,
        expect_keywords=("fever", "pain"),
        expect_source_contains="aspirin",
    )
    result = _result(
        answer="Aspirin reduces fever and pain [1].",
        grounded=True,
        source_texts=("Aspirin reduces fever and pain.",),
    )
    score = score_item(item, result)
    assert score.grounded_correct
    assert score.retrieval_hit is True
    assert score.relevant
    assert score.citations_valid


def test_missing_keyword_marks_irrelevant() -> None:
    item = GoldenItem(id="x", question="q", expect_grounded=True, expect_keywords=("storage",))
    score = score_item(item, _result(answer="Aspirin reduces fever.", grounded=True))
    assert score.relevant is False


def test_out_of_corpus_requires_abstention() -> None:
    item = GoldenItem(id="x", question="capital of France?", expect_grounded=False)
    abstained = score_item(item, _result(answer="I don't know.", grounded=False))
    answered = score_item(item, _result(answer="Paris [1].", grounded=True))
    assert abstained.grounded_correct and abstained.relevant
    assert answered.grounded_correct is False and answered.relevant is False


def test_invalid_citation_fails_validity() -> None:
    item = GoldenItem(id="x", question="q", expect_grounded=True)
    score = score_item(item, _result(grounded=True, invalid_citations=(5,)))
    assert score.citations_valid is False


def test_summary_rates() -> None:
    item = GoldenItem(id="x", question="q", expect_grounded=True, expect_source_contains="a")
    scores = [
        score_item(item, _result(grounded=True, source_texts=("a",))),
        score_item(item, _result(grounded=True, source_texts=("b",))),
    ]
    summary = summarize(scores)
    assert summary["retrieval_hit_rate"] == 50.0
    assert summary["grounding_accuracy"] == 100.0
