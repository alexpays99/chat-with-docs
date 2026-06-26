"""Shared FastAPI dependencies for the API layer."""

from __future__ import annotations

from typing import Annotated, cast

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import ConfigurationError
from app.db.session import get_session
from app.generation.client import GenerationClient
from app.generation.service import ChatService
from app.ingestion.embedding import EmbeddingClient
from app.ingestion.service import IngestionService
from app.retrieval.service import RetrievalService

SessionDep = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_embedding_client(request: Request) -> EmbeddingClient | None:
    # None when no API key is configured; the service raises ConfigurationError only when
    # embedding is actually needed, so input validation (type/size) reports first.
    return cast("EmbeddingClient | None", getattr(request.app.state, "embedding_client", None))


EmbeddingClientDep = Annotated[EmbeddingClient | None, Depends(get_embedding_client)]


def get_ingestion_service(
    session: SessionDep,
    embedding_client: EmbeddingClientDep,
    settings: SettingsDep,
) -> IngestionService:
    return IngestionService(session, embedding_client, settings)


IngestionServiceDep = Annotated[IngestionService, Depends(get_ingestion_service)]


def get_retrieval_service(
    session: SessionDep,
    embedding_client: EmbeddingClientDep,
    settings: SettingsDep,
) -> RetrievalService:
    return RetrievalService(session, embedding_client, settings)


RetrievalServiceDep = Annotated[RetrievalService, Depends(get_retrieval_service)]


def get_generation_client(request: Request) -> GenerationClient:
    # Required for chat: raise (503) before streaming starts when no API key is configured.
    client = getattr(request.app.state, "generation_client", None)
    if client is None:
        raise ConfigurationError("ANTHROPIC_API_KEY is not configured; cannot generate answers.")
    return cast("GenerationClient", client)


GenerationClientDep = Annotated[GenerationClient, Depends(get_generation_client)]


def get_chat_service(
    retrieval: RetrievalServiceDep,
    generation: GenerationClientDep,
    settings: SettingsDep,
) -> ChatService:
    return ChatService(retrieval, generation, settings)


ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
