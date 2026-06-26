"""Streaming chat endpoint (Server-Sent Events): grounded, cited answers."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.api.deps import ChatServiceDep
from app.api.schemas import ChatRequest, PassageOut, SourceRef
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.generation.events import DoneEvent, SourcesEvent, TokenEvent
from app.generation.service import ChatService

logger = get_logger(__name__)

router = APIRouter(tags=["chat"])


def _sse(payload: dict[str, object]) -> str:
    return f"data: {json.dumps(payload)}\n\n"


def _sources_payload(event: SourcesEvent) -> dict[str, object]:
    sources = [
        PassageOut(
            citation=p.citation,
            score=p.score,
            content=p.chunk.content,
            source=SourceRef(filename=p.chunk.filename, page=p.chunk.page, section=p.chunk.section),
            chunk_id=p.chunk.chunk_id,
        ).model_dump(mode="json")
        for p in event.passages
    ]
    return {"type": "sources", "sources": sources}


async def _event_stream(service: ChatService, query: str) -> AsyncIterator[str]:
    try:
        async for event in service.stream_answer(query):
            if isinstance(event, SourcesEvent):
                yield _sse(_sources_payload(event))
            elif isinstance(event, TokenEvent):
                yield _sse({"type": "token", "text": event.text})
            elif isinstance(event, DoneEvent):
                yield _sse(
                    {
                        "type": "done",
                        "grounded": event.grounded,
                        "citations": {
                            "valid": event.valid_citations,
                            "invalid": event.invalid_citations,
                        },
                    }
                )
    except AppError as exc:
        # The stream has already started (HTTP 200); surface the failure as a final event.
        logger.warning("chat_stream_error", code=exc.error_code, message=exc.message)
        yield _sse({"type": "error", "message": exc.message})


@router.post("/chat/stream")
async def chat_stream(payload: ChatRequest, service: ChatServiceDep) -> StreamingResponse:
    return StreamingResponse(
        _event_stream(service, payload.query),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
