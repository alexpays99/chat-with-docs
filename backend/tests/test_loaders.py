"""Loaders: extraction, markdown structure, PDF paging, dispatch."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from app.core.exceptions import UnsupportedFileTypeError
from app.ingestion import loaders


def test_load_txt_single_segment() -> None:
    segments = loaders.load_txt(b"hello world")
    assert len(segments) == 1
    assert segments[0].text == "hello world"
    assert segments[0].page is None


def test_load_markdown_splits_sections() -> None:
    md = b"# Intro\nalpha\n## Dosage\nbeta"
    segments = loaders.load_markdown(md)
    assert [(s.section, s.text) for s in segments] == [("Intro", "alpha"), ("Dosage", "beta")]


def test_load_markdown_without_heading() -> None:
    segments = loaders.load_markdown(b"just text")
    assert len(segments) == 1
    assert segments[0].section is None


def test_load_pdf_assigns_pages_and_skips_blank(monkeypatch: pytest.MonkeyPatch) -> None:
    pages = [
        SimpleNamespace(extract_text=lambda: "page one"),
        SimpleNamespace(extract_text=lambda: "   "),
        SimpleNamespace(extract_text=lambda: "page three"),
    ]
    monkeypatch.setattr(loaders.pypdf, "PdfReader", lambda _stream: SimpleNamespace(pages=pages))
    segments = loaders.load_pdf(b"%PDF-fake")
    assert [(s.page, s.text) for s in segments] == [(1, "page one"), (3, "page three")]


def test_unsupported_extension_raises() -> None:
    with pytest.raises(UnsupportedFileTypeError):
        loaders.load_document("data.csv", b"a,b,c")
