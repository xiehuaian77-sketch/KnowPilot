"""Admin knowledge-base management: create, list, delete, and upload."""

import uuid
from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field

from app.api.deps import CurrentAdmin, DBSession
from app.core.config import settings
from app.services.knowledge_base import KnowledgeBaseService
from app.services.rag.embeddings import EmbeddingService
from app.services.rag.vectorstore import PgVectorStore

router = APIRouter()


class KnowledgeBaseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None


class KnowledgeBaseRead(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    collection_name: str
    document_count: int


class KnowledgeBaseList(BaseModel):
    items: list[KnowledgeBaseRead]


def _read(kb: Any, document_count: int) -> KnowledgeBaseRead:
    return KnowledgeBaseRead(
        id=kb.id,
        name=kb.name,
        description=kb.description,
        collection_name=kb.collection_name,
        document_count=document_count,
    )


@router.get("", response_model=KnowledgeBaseList)
async def list_knowledge_bases(db: DBSession, _admin: CurrentAdmin) -> Any:
    rows = await KnowledgeBaseService(db).list_all()
    return KnowledgeBaseList(items=[_read(kb, count) for kb, count in rows])


@router.post("", response_model=KnowledgeBaseRead, status_code=status.HTTP_201_CREATED)
async def create_knowledge_base(
    payload: KnowledgeBaseCreate,
    db: DBSession,
    admin: CurrentAdmin,
) -> Any:
    kb = await KnowledgeBaseService(db).create(
        name=payload.name,
        description=payload.description,
        owner_id=admin.id,
    )
    return _read(kb, 0)


@router.delete("/{kb_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_knowledge_base(kb_id: uuid.UUID, db: DBSession, _admin: CurrentAdmin) -> None:
    service = KnowledgeBaseService(db)
    kb = await service.get(kb_id)
    if kb is None:
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    embedder = EmbeddingService(settings.rag)
    store = PgVectorStore(settings=settings.rag, embedding_service=embedder)
    try:
        await service.delete(kb, store=store)
    finally:
        await store.aclose()


@router.post("/{kb_id}/documents", status_code=status.HTTP_201_CREATED)
async def upload_document(
    kb_id: uuid.UUID,
    db: DBSession,
    _admin: CurrentAdmin,
    file: UploadFile = File(...),
) -> dict[str, Any]:
    service = KnowledgeBaseService(db)
    kb = await service.get(kb_id)
    if kb is None:
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    raw = await file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="Upload a UTF-8 text or Markdown file") from exc
    embedder = EmbeddingService(settings.rag)
    row = await service.ingest_text(
        kb=kb,
        filename=file.filename or "document.txt",
        text=text,
        embedder=embedder,
        rag_settings=settings.rag,
    )
    return {"id": str(row.id), "filename": row.filename, "chunk_count": row.chunk_count}
