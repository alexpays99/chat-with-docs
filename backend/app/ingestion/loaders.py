"""Extract text from uploaded PDF / TXT / Markdown into structure-aware segments."""

from __future__ import annotations

import io
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pypdf

from app.core.exceptions import UnsupportedFileTypeError

_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


@dataclass(frozen=True, slots=True)
class Segment:
    """A unit of source text with optional provenance, never split across pages/sections."""

    text: str
    page: int | None = None
    section: str | None = None


def load_txt(data: bytes) -> list[Segment]:
    text = data.decode("utf-8", errors="replace").strip()
    return [Segment(text=text)] if text else []


def load_markdown(data: bytes) -> list[Segment]:
    text = data.decode("utf-8", errors="replace")
    segments: list[Segment] = []
    section: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        body = "\n".join(buffer).strip()
        if body:
            segments.append(Segment(text=body, section=section))

    for line in text.splitlines():
        heading = _HEADING.match(line)
        if heading:
            flush()
            buffer = []
            section = heading.group(2).strip()
        else:
            buffer.append(line)
    flush()
    return segments


def load_pdf(data: bytes) -> list[Segment]:
    reader = pypdf.PdfReader(io.BytesIO(data))
    segments: list[Segment] = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            segments.append(Segment(text=text, page=page_number))
    return segments


_LOADERS: dict[str, Callable[[bytes], list[Segment]]] = {
    ".txt": load_txt,
    ".md": load_markdown,
    ".markdown": load_markdown,
    ".pdf": load_pdf,
}


def load_document(filename: str, data: bytes) -> list[Segment]:
    """Dispatch to a loader by file extension; raise for unsupported types."""
    loader = _LOADERS.get(Path(filename).suffix.lower())
    if loader is None:
        raise UnsupportedFileTypeError(
            f"Unsupported file type for '{filename}'. Supported: pdf, txt, md."
        )
    return loader(data)
