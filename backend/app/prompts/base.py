"""Prompt template contract."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.retrieval.models import Passage


@dataclass(frozen=True, slots=True)
class RenderedPrompt:
    version: str
    system: str
    user: str


class PromptTemplate(Protocol):
    version: str

    def render(self, question: str, passages: list[Passage]) -> RenderedPrompt: ...
