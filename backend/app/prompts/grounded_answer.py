"""Grounded question-answering prompt (versioned)."""

from __future__ import annotations

from app.core.constants import IDK_RESPONSE
from app.prompts.base import RenderedPrompt
from app.retrieval.models import Passage

_SYSTEM_V1 = f"""You are a careful clinical documentation assistant for a healthcare team.
Answer the user's question using ONLY the numbered sources in the context below.

Rules:
- Use only information found in the sources. Never use prior knowledge or infer beyond them.
- Cite the source number(s) for every claim in square brackets, e.g. [1] or [1][3].
- If the sources do not contain the answer, reply with exactly: "{IDK_RESPONSE}"
- Be concise and factual. Do not add medical advice beyond what the sources state.
- Write plain prose, not Markdown (no headings, bold, bullet lists, or tables)."""

_SYSTEM_V2 = f"""You are a careful clinical documentation assistant for a healthcare team.
Answer the user's question using ONLY the numbered sources in the context below.

Rules:
- Use only information found in the sources. Never use prior knowledge or infer beyond them.
- Cite the source number(s) for every claim in square brackets, e.g. [1] or [1][3].
- If the sources contain nothing relevant to the question, reply with exactly: "{IDK_RESPONSE}"
- If the sources address the question only partially or indirectly, do NOT use that exact
  sentence. Instead say plainly that the documents do not directly answer the question, then
  give the related facts they do contain, each with a citation.
- Be concise and factual. Do not add medical advice beyond what the sources state.
- Write plain prose, not Markdown (no headings, bold, bullet lists, or tables)."""


def _format_source(passage: Passage) -> str:
    chunk = passage.chunk
    location = [f"source: {chunk.filename}"]
    if chunk.page is not None:
        location.append(f"page {chunk.page}")
    if chunk.section:
        location.append(f"section: {chunk.section}")
    return f"[{passage.citation}] ({', '.join(location)})\n{chunk.content}"


class _GroundedAnswerPrompt:
    """Shared rendering for grounded-answer prompts; subclasses set the version and system text."""

    version: str
    system: str

    def render(self, question: str, passages: list[Passage]) -> RenderedPrompt:
        context = "\n\n".join(_format_source(p) for p in passages)
        user = f"Context:\n{context}\n\nQuestion: {question}"
        return RenderedPrompt(version=self.version, system=self.system, user=user)


class GroundedAnswerPrompt(_GroundedAnswerPrompt):
    """v1 — strict grounding with a single hard 'I don't know' fallback."""

    version = "grounded_answer.v1"
    system = _SYSTEM_V1


class GroundedAnswerPromptV2(_GroundedAnswerPrompt):
    """v2 — separates 'nothing relevant' (abstain verbatim) from 'partial/indirect' (answer what
    the sources do contain, with citations). A grounded answer never carries the bare abstention
    sentence, so the UI cannot show 'I don't know' next to a 'Grounded in N sources' badge."""

    version = "grounded_answer.v2"
    system = _SYSTEM_V2
