"""Chat orchestration: event sequence, grounding, and the empty-context short-circuit."""

from __future__ import annotations

from app.core.config import Settings
from app.core.constants import IDK_RESPONSE
from app.generation.events import DoneEvent, SourcesEvent, TokenEvent
from app.generation.service import ChatService

from tests.fakes import (
    StubGenerationClient,
    StubRetrievalService,
    WhitespaceTokenizer,
    make_context,
    make_passage,
)


async def _collect(service: ChatService, query: str) -> list[object]:
    return [event async for event in service.stream_answer(query)]


async def test_streams_sources_tokens_then_grounded_done() -> None:
    context = make_context([make_passage(1, "aspirin reduces fever")])
    generation = StubGenerationClient(["Aspirin ", "reduces fever [1]."])
    service = ChatService(
        StubRetrievalService(context),  # type: ignore[arg-type]
        generation,  # type: ignore[arg-type]
        Settings(),
        tokenizer=WhitespaceTokenizer(),
    )

    events = await _collect(service, "what reduces fever")

    assert isinstance(events[0], SourcesEvent)
    assert len(events[0].passages) == 1
    tokens = [e.text for e in events if isinstance(e, TokenEvent)]
    assert tokens == ["Aspirin ", "reduces fever [1]."]
    done = events[-1]
    assert isinstance(done, DoneEvent)
    assert done.grounded is True
    assert done.valid_citations == [1]


async def test_empty_context_abstains_without_calling_llm() -> None:
    generation = StubGenerationClient(["should not be used"])
    service = ChatService(
        StubRetrievalService(make_context([])),  # type: ignore[arg-type]
        generation,  # type: ignore[arg-type]
        Settings(),
        tokenizer=WhitespaceTokenizer(),
    )

    events = await _collect(service, "unrelated question")

    assert generation.called is False
    assert [e.text for e in events if isinstance(e, TokenEvent)] == [IDK_RESPONSE]
    done = events[-1]
    assert isinstance(done, DoneEvent)
    assert done.grounded is False


async def test_hallucinated_citation_marks_not_grounded() -> None:
    context = make_context([make_passage(1, "aspirin reduces fever")])
    generation = StubGenerationClient(["Per [2], it does."])  # cites a source that wasn't supplied
    service = ChatService(
        StubRetrievalService(context),  # type: ignore[arg-type]
        generation,  # type: ignore[arg-type]
        Settings(),
        tokenizer=WhitespaceTokenizer(),
    )

    done = (await _collect(service, "q"))[-1]
    assert isinstance(done, DoneEvent)
    assert done.grounded is False
    assert done.invalid_citations == [2]
