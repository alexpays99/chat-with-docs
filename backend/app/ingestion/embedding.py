"""Batched embedding via the OpenAI async SDK."""

from __future__ import annotations

from itertools import batched

from openai import AsyncOpenAI, OpenAIError

from app.core.config import Settings
from app.core.constants import EMBEDDING_DIM
from app.core.exceptions import ExternalServiceError
from app.core.logging import get_logger

logger = get_logger(__name__)


class EmbeddingClient:
    def __init__(
        self,
        client: AsyncOpenAI,
        model: str,
        batch_size: int,
        dim: int = EMBEDDING_DIM,
    ) -> None:
        self._client = client
        self._model = model
        self._batch_size = batch_size
        self._dim = dim

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed texts in batches, preserving input order; raise on failure or dim mismatch."""
        vectors: list[list[float]] = []
        for batch in batched(texts, self._batch_size):
            try:
                response = await self._client.embeddings.create(
                    model=self._model, input=list(batch)
                )
            except OpenAIError as exc:
                logger.error("embedding_failed", error=str(exc))
                raise ExternalServiceError("Embedding request failed.") from exc
            for item in sorted(response.data, key=lambda d: d.index):
                got = len(item.embedding)
                if got != self._dim:
                    raise ExternalServiceError(
                        f"Unexpected embedding dimension {got} (expected {self._dim})."
                    )
                vectors.append(list(item.embedding))
        return vectors


def build_embedding_client(settings: Settings) -> EmbeddingClient | None:
    """Build the client, or None when no API key is configured (health stays up without one)."""
    if settings.openai_api_key is None:
        return None
    client = AsyncOpenAI(
        api_key=settings.openai_api_key.get_secret_value(),
        timeout=settings.openai_timeout_seconds,
        max_retries=settings.openai_max_retries,
    )
    return EmbeddingClient(client, settings.embedding_model, settings.embedding_batch_size)
