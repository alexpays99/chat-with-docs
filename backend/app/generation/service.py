"""Chat orchestration: retrieve -> prompt -> stream -> validate citations."""

from __future__ import annotations

from collections.abc import AsyncIterator

from app.core.constants import IDK_RESPONSE
from app.generation.citations import validate_citations
from app.generation.client import GenerationClient
from app.generation.events import ChatEvent, DoneEvent, SourcesEvent, TokenEvent
from app.prompts.registry import DEFAULT_PROMPT_VERSION, get_prompt
from app.retrieval.service import RetrievalService


class ChatService:
    def __init__(
        self,
        retrieval: RetrievalService,
        generation: GenerationClient,
        prompt_version: str = DEFAULT_PROMPT_VERSION,
    ) -> None:
        self._retrieval = retrieval
        self._generation = generation
        self._prompt_version = prompt_version

    async def stream_answer(self, query: str) -> AsyncIterator[ChatEvent]:
        context = await self._retrieval.retrieve(query)
        yield SourcesEvent(passages=context.passages)

        # No supporting context: abstain without spending an LLM call.
        if not context.passages:
            yield TokenEvent(text=IDK_RESPONSE)
            yield DoneEvent(grounded=False, valid_citations=[], invalid_citations=[])
            return

        prompt = get_prompt(self._prompt_version).render(query, context.passages)
        parts: list[str] = []
        async for delta in self._generation.stream(system=prompt.system, user=prompt.user):
            parts.append(delta)
            yield TokenEvent(text=delta)

        validation = validate_citations("".join(parts), len(context.passages))
        yield DoneEvent(
            grounded=validation.grounded,
            valid_citations=validation.valid,
            invalid_citations=validation.invalid,
        )
