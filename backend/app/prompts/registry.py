"""Prompt version registry."""

from __future__ import annotations

from app.prompts.base import PromptTemplate
from app.prompts.grounded_answer import GroundedAnswerPrompt, GroundedAnswerPromptV2

_REGISTRY: dict[str, PromptTemplate] = {
    p.version: p for p in (GroundedAnswerPrompt(), GroundedAnswerPromptV2())
}

DEFAULT_PROMPT_VERSION = GroundedAnswerPromptV2.version


def get_prompt(version: str) -> PromptTemplate:
    if version not in _REGISTRY:
        raise KeyError(f"Unknown prompt version: {version}")
    return _REGISTRY[version]
