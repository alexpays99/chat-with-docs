"""Per-query cost computation."""

from __future__ import annotations

from app.core.config import Settings
from app.core.cost import compute_cost


def test_cost_uses_configured_prices() -> None:
    settings = Settings(
        price_embedding_per_mtok=0.02,
        price_llm_input_per_mtok=3.0,
        price_llm_output_per_mtok=15.0,
    )
    cost = compute_cost(
        embedding_tokens=1_000_000,
        llm_input_tokens=1_000_000,
        llm_output_tokens=1_000_000,
        settings=settings,
    )
    assert cost.usd == 18.02  # 0.02 + 3 + 15


def test_zero_tokens_zero_cost() -> None:
    cost = compute_cost(
        embedding_tokens=0, llm_input_tokens=0, llm_output_tokens=0, settings=Settings()
    )
    assert cost.usd == 0.0
