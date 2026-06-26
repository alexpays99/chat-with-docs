"""Domain events emitted while answering a chat query (mapped to SSE by the route)."""

from __future__ import annotations

from dataclasses import dataclass

from app.retrieval.models import Passage


@dataclass(frozen=True, slots=True)
class SourcesEvent:
    passages: list[Passage]


@dataclass(frozen=True, slots=True)
class TokenEvent:
    text: str


@dataclass(frozen=True, slots=True)
class DoneEvent:
    grounded: bool
    valid_citations: list[int]
    invalid_citations: list[int]


ChatEvent = SourcesEvent | TokenEvent | DoneEvent
