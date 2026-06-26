"""Hybrid retrieval endpoint (no generation) — inspect grounded passages + citations."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import RetrievalServiceDep
from app.api.schemas import PassageOut, SearchRequest, SearchResponse, SourceRef

router = APIRouter(tags=["search"])


@router.post("/search", response_model=SearchResponse)
async def search(payload: SearchRequest, service: RetrievalServiceDep) -> SearchResponse:
    context = await service.retrieve(payload.query)
    return SearchResponse(
        query=payload.query,
        passages=[
            PassageOut(
                citation=p.citation,
                score=p.score,
                content=p.chunk.content,
                source=SourceRef(
                    filename=p.chunk.filename, page=p.chunk.page, section=p.chunk.section
                ),
                chunk_id=p.chunk.chunk_id,
            )
            for p in context.passages
        ],
    )
