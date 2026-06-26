"""Chat orchestration: retrieve -> prompt -> stream -> validate citations -> log cost."""

from __future__ import annotations

from collections.abc import AsyncIterator
from time import perf_counter

from app.core.config import Settings
from app.core.constants import IDK_RESPONSE
from app.core.cost import compute_cost
from app.core.logging import get_logger
from app.generation.citations import validate_citations
from app.generation.client import GenerationClient, LlmUsage
from app.generation.events import ChatEvent, DoneEvent, SourcesEvent, TokenEvent
from app.ingestion.chunking import Tokenizer, get_tokenizer
from app.prompts.registry import DEFAULT_PROMPT_VERSION, get_prompt
from app.retrieval.service import RetrievalService

logger = get_logger(__name__)


class ChatService:
    def __init__(
        self,
        retrieval: RetrievalService,
        generation: GenerationClient,
        settings: Settings,
        tokenizer: Tokenizer | None = None,
        prompt_version: str = DEFAULT_PROMPT_VERSION,
    ) -> None:
        self._retrieval = retrieval
        self._generation = generation
        self._settings = settings
        self._tokenizer = tokenizer or get_tokenizer()
        self._prompt_version = prompt_version

    async def stream_answer(self, query: str) -> AsyncIterator[ChatEvent]:
        started = perf_counter()
        context = await self._retrieval.retrieve(query)
        yield SourcesEvent(passages=context.passages)

        # No supporting context: abstain without spending an LLM call.
        if not context.passages:
            yield TokenEvent(text=IDK_RESPONSE)
            self._log_cost(query, len(context.passages), None, started)
            yield DoneEvent(grounded=False, valid_citations=[], invalid_citations=[])
            return

        prompt = get_prompt(self._prompt_version).render(query, context.passages)
        usage: list[LlmUsage] = []
        parts: list[str] = []
        async for delta in self._generation.stream(
            system=prompt.system, user=prompt.user, on_usage=usage.append
        ):
            parts.append(delta)
            yield TokenEvent(text=delta)

        validation = validate_citations("".join(parts), len(context.passages))
        self._log_cost(query, len(context.passages), usage[0] if usage else None, started)
        yield DoneEvent(
            grounded=validation.grounded,
            valid_citations=validation.valid,
            invalid_citations=validation.invalid,
        )

    def _log_cost(self, query: str, sources: int, usage: LlmUsage | None, started: float) -> None:
        cost = compute_cost(
            embedding_tokens=self._tokenizer.count(query),
            llm_input_tokens=usage.input_tokens if usage else 0,
            llm_output_tokens=usage.output_tokens if usage else 0,
            settings=self._settings,
        )
        logger.info(
            "query_cost",
            latency_ms=round((perf_counter() - started) * 1000, 1),
            sources=sources,
            embedding_tokens=cost.embedding_tokens,
            llm_input_tokens=cost.llm_input_tokens,
            llm_output_tokens=cost.llm_output_tokens,
            usd=cost.usd,
        )
