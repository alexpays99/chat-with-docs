"""Pydantic request/response models for the API boundary."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.db.models import DocumentStatus


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    content_type: str
    byte_size: int
    status: DocumentStatus
    chunk_count: int
    created_at: datetime


class SourceRef(BaseModel):
    filename: str
    page: int | None
    section: str | None


class PassageOut(BaseModel):
    citation: int
    score: float
    content: str
    source: SourceRef
    chunk_id: uuid.UUID


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)


class SearchResponse(BaseModel):
    query: str
    passages: list[PassageOut]


class ChatRequest(BaseModel):
    query: str = Field(min_length=1)
