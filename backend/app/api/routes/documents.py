"""Document upload and listing."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, UploadFile, status
from sqlalchemy import select

from app.api.deps import IngestionServiceDep, SessionDep
from app.api.schemas import DocumentResponse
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
