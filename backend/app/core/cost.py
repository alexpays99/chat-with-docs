"""Per-query cost computation from token counts and configurable prices."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.config import Settings
from app.core.constants import TOKENS_PER_MILLION


@dataclass(frozen=True, slots=True)
class QueryCost:
    embedding_tokens: int
    llm_input_tokens: int
    llm_output_tokens: int
    usd: float


def compute_cost(
    *,
    embedding_tokens: int,
    llm_input_tokens: int,
    llm_output_tokens: int,
    settings: Settings,
) -> QueryCost:
    usd = (
        embedding_tokens * settings.price_embedding_per_mtok
        + llm_input_tokens * settings.price_llm_input_per_mtok
        + llm_output_tokens * settings.price_llm_output_per_mtok
    ) / TOKENS_PER_MILLION
    return QueryCost(
        embedding_tokens=embedding_tokens,
        llm_input_tokens=llm_input_tokens,
        llm_output_tokens=llm_output_tokens,
        usd=round(usd, 6),
    )
