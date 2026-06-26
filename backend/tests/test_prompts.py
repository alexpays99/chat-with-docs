"""Grounded-answer prompt rendering."""

from __future__ import annotations

from app.core.constants import IDK_RESPONSE
from app.prompts.registry import DEFAULT_PROMPT_VERSION, get_prompt

from tests.fakes import make_passage


def test_renders_numbered_cited_context() -> None:
    prompt = get_prompt(DEFAULT_PROMPT_VERSION)
    passages = [
        make_passage(1, "aspirin reduces fever", filename="label.txt", page=2, section="Dosage"),
        make_passage(2, "store at room temperature", filename="label.txt"),
    ]
    rendered = prompt.render("What reduces fever?", passages)

    assert rendered.version == DEFAULT_PROMPT_VERSION
    assert IDK_RESPONSE in rendered.system
    assert "[1] (source: label.txt, page 2, section: Dosage)" in rendered.user
    assert "[2] (source: label.txt)" in rendered.user
    assert "aspirin reduces fever" in rendered.user
    assert "What reduces fever?" in rendered.user


def test_unknown_version_raises() -> None:
    try:
        get_prompt("does-not-exist")
    except KeyError:
        return
    raise AssertionError("expected KeyError")
