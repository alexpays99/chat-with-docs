"""Streaming Claude client (Anthropic async SDK)."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass

from anthropic import APIError, AsyncAnthropic

from app.core.config import Settings
from app.core.exceptions import ExternalServiceError
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True, slots=True)
class LlmUsage:
    input_tokens: int
    output_tokens: int


class GenerationClient:
    def __init__(
        self,
        client: AsyncAnthropic,
        model: str,
        max_tokens: int,
        temperature: float,
    ) -> None:
        self._client = client
        self._model = model
        self._max_tokens = max_tokens
        self._temperature = temperature

    async def stream(
        self,
        *,
        system: str,
        user: str,
        on_usage: Callable[[LlmUsage], None] | None = None,
    ) -> AsyncIterator[str]:
        """Yield answer text deltas; report token usage via ``on_usage`` when complete."""
        try:
            async with self._client.messages.stream(
                model=self._model,
                max_tokens=self._max_tokens,
                temperature=self._temperature,
                system=system,
                messages=[{"role": "user", "content": user}],
            ) as stream:
                async for delta in stream.text_stream:
                    yield delta
                if on_usage is not None:
                    usage = (await stream.get_final_message()).usage
                    on_usage(LlmUsage(usage.input_tokens, usage.output_tokens))
        except APIError as exc:
            # Log the provider's real error for the audit trail; keep the client message generic.
            logger.error("generation_failed", error=str(exc))
            raise ExternalServiceError("Answer generation failed.") from exc


def build_generation_client(settings: Settings) -> GenerationClient | None:
    """Build the client, or None when no API key is configured."""
    if settings.anthropic_api_key is None:
        return None
    client = AsyncAnthropic(
        api_key=settings.anthropic_api_key.get_secret_value(),
        timeout=settings.anthropic_timeout_seconds,
        max_retries=settings.anthropic_max_retries,
    )
    return GenerationClient(
        client, settings.llm_model, settings.llm_max_tokens, settings.llm_temperature
    )
