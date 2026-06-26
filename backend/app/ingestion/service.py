"""Orchestrates upload -> load -> chunk -> embed -> persist."""

from __future__ import annotations

import hashlib

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import ConfigurationError, EmptyDocumentError, FileTooLargeError
from app.core.logging import get_logger
from app.db.models import Chunk, Document, DocumentStatus
from app.ingestion.chunking import Tokenizer, chunk_segments, get_tokenizer
from app.ingestion.embedding import EmbeddingClient
from app.ingestion.loaders import load_document

logger = get_logger(__name__)


class IngestionService:
    def __init__(
        self,
        session: AsyncSession,
        embedding_client: EmbeddingClient | None,
        settings: Settings,
        tokenizer: Tokenizer | None = None,
    ) -> None:
        self._session = session
        self._embedding = embedding_client
        self._settings = settings
        self._tokenizer = tokenizer or get_tokenizer()

    async def ingest(self, *, filename: str, content_type: str, data: bytes) -> Document:
        if len(data) > self._settings.max_upload_bytes:
            raise FileTooLargeError(
                f"File exceeds the {self._settings.max_upload_bytes} byte limit."
            )

        sha256 = hashlib.sha256(data).hexdigest()
        existing = await self._session.scalar(select(Document).where(Document.sha256 == sha256))
        if existing is not None:
            logger.info("ingest_duplicate", document_id=str(existing.id))
            return existing

        segments = load_document(filename, data)
        chunks = chunk_segments(
            segments,
            tokenizer=self._tokenizer,
            max_tokens=self._settings.chunk_max_tokens,
            overlap_tokens=self._settings.chunk_overlap_tokens,
        )
        if not chunks:
            raise EmptyDocumentError("No extractable text found in the document.")

        if self._embedding is None:
            raise ConfigurationError("OPENAI_API_KEY is not configured; cannot ingest documents.")
        embeddings = await self._embedding.embed_texts([c.content for c in chunks])

        document = Document(
            filename=filename,
            content_type=content_type,
            byte_size=len(data),
            sha256=sha256,
            status=DocumentStatus.READY.value,
            chunk_count=len(chunks),
            chunks=[
                Chunk(
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    token_count=chunk.token_count,
                    page=chunk.page,
                    section=chunk.section,
                    embedding=embedding,
                )
                for chunk, embedding in zip(chunks, embeddings, strict=True)
            ],
        )
        self._session.add(document)
        await self._session.commit()
        await self._session.refresh(document)
        logger.info("ingest_complete", document_id=str(document.id), chunks=len(chunks))
        return document
