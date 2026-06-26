"""Hybrid retrieval: vector + keyword search fused with RRF, then assembled."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.ingestion.embedding import EmbeddingClient
from app.retrieval.assembler import assemble_context
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.keyword import keyword_search
from app.retrieval.models import AssembledContext, RetrievedChunk
from app.retrieval.vector import vector_search


class RetrievalService:
    def __init__(
        self,
        session: AsyncSession,
        embedding_client: EmbeddingClient | None,
        settings: Settings,
    ) -> None:
        self._session = session
        self._embedding = embedding_client
        self._settings = settings

    async def retrieve(self, query: str) -> AssembledContext:
        """Run both retrievers, fuse by RRF, and assemble a budgeted context.

        Without an embedding client (no API key) this degrades to keyword-only retrieval.
        Searches run sequentially: a single AsyncSession is not safe for concurrent queries.
        """
        top_k = self._settings.retrieval_top_k
        keyword_hits = await keyword_search(self._session, query, top_k)

        vector_hits: list[RetrievedChunk] = []
        if self._embedding is not None:
            query_embedding = (await self._embedding.embed_texts([query]))[0]
            vector_hits = await vector_search(self._session, query_embedding, top_k)

        by_id: dict[uuid.UUID, RetrievedChunk] = {}
        for hit in (*vector_hits, *keyword_hits):
            by_id.setdefault(hit.chunk_id, hit)

        fused = reciprocal_rank_fusion(
            [[h.chunk_id for h in vector_hits], [h.chunk_id for h in keyword_hits]],
            k=self._settings.rrf_k,
        )
        scored = [(by_id[chunk_id], score) for chunk_id, score in fused]
        return assemble_context(scored, max_tokens=self._settings.context_max_tokens)
