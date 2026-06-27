"""Document upload, listing, and deletion."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, File, UploadFile, status
from sqlalchemy import select

from app.api.deps import IngestionServiceDep, SessionDep
from app.api.schemas import DocumentResponse
from app.core.exceptions import NotFoundError
from app.db.models import Document

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: Annotated[UploadFile, File(...)],
    service: IngestionServiceDep,
) -> DocumentResponse:
    data = await file.read()
    document = await service.ingest(
        filename=file.filename or "upload",
        content_type=file.content_type or "application/octet-stream",
        data=data,
    )
    return DocumentResponse.model_validate(document)


@router.get("", response_model=list[DocumentResponse])
async def list_documents(session: SessionDep) -> list[DocumentResponse]:
    documents = await session.scalars(select(Document).order_by(Document.created_at.desc()))
    return [DocumentResponse.model_validate(d) for d in documents]


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(document_id: uuid.UUID, session: SessionDep) -> None:
    # passive_deletes + FK ON DELETE CASCADE remove the chunks at the DB level.
    document = await session.get(Document, document_id)
    if document is None:
        raise NotFoundError(f"Document {document_id} not found.")
    await session.delete(document)
    await session.commit()
