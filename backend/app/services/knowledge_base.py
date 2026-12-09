"""Create, list, delete, and ingest documents for a knowledge base."""

import uuid
from pathlib import Path
from typing import Any

from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.knowledge_base import KnowledgeBase
from app.db.models.rag_document import RAGDocument
from app.services.rag.config import RAGSettings
from app.services.rag.models import Document, DocumentMetadata, DocumentPage, DocumentPageChunk
from app.services.rag.vectorstore import PgVectorStore


def _collection_name(kb_id: uuid.UUID) -> str:
    return "kb_" + kb_id.hex[:16]


class KnowledgeBaseService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        *,
        name: str,
        description: str | None,
        owner_id: uuid.UUID | None,
    ) -> KnowledgeBase:
        kb_id = uuid.uuid4()
        kb = KnowledgeBase(
            id=kb_id,
            name=name.strip(),
            description=description,
            collection_name=_collection_name(kb_id),
            owner_id=owner_id,
        )
        self.db.add(kb)
        await self.db.commit()
        await self.db.refresh(kb)
        return kb

    async def list_all(self) -> list[tuple[KnowledgeBase, int]]:
        stmt = (
            select(KnowledgeBase, func.count(RAGDocument.id))
            .outerjoin(RAGDocument, RAGDocument.knowledge_base_id == KnowledgeBase.id)
            .group_by(KnowledgeBase.id)
            .order_by(KnowledgeBase.created_at.desc())
        )
        rows = (await self.db.execute(stmt)).all()
        return [(kb, int(count)) for kb, count in rows]

    async def get(self, kb_id: uuid.UUID) -> KnowledgeBase | None:
        return await self.db.get(KnowledgeBase, kb_id)

    async def delete(self, kb: KnowledgeBase, store: PgVectorStore | None = None) -> None:
        if store is not None:
            await store.delete_collection(kb.collection_name)
        await self.db.delete(kb)
        await self.db.commit()

    async def ingest_text(
        self,
        *,
        kb: KnowledgeBase,
        filename: str,
        text: str,
        embedder: Any,
        rag_settings: RAGSettings,
    ) -> RAGDocument:
        """Chunk, embed, and store one text document inside the knowledge base."""
        doc_id = str(uuid.uuid4())
        splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
        pieces = splitter.split_text(text) or [text]
        chunked = [
            DocumentPageChunk(
                page_num=1,
                content=piece,
                chunk_content=piece,
                chunk_num=index,
                parent_doc_id=doc_id,
            )
            for index, piece in enumerate(pieces)
        ]
        document = Document(
            id=doc_id,
            pages=[DocumentPage(page_num=1, content=text, parent_doc_id=doc_id)],
            chunked_pages=chunked,
            metadata=DocumentMetadata(
                filename=filename,
                filesize=len(text.encode()),
                filetype=Path(filename).suffix or ".txt",
                additional_info={"knowledge_base_id": str(kb.id)},
            ),
        )
        store = PgVectorStore(settings=rag_settings, embedding_service=embedder)  # type: ignore[arg-type]
        try:
            await store.insert_document(kb.collection_name, document)
        finally:
            await store.aclose()

        row = RAGDocument(
            collection_name=kb.collection_name,
            knowledge_base_id=kb.id,
            filename=filename,
            filesize=len(text.encode()),
            filetype=Path(filename).suffix or ".txt",
            status="completed",
            vector_document_id=doc_id,
            chunk_count=len(chunked),
        )
        self.db.add(row)
        await self.db.commit()
        await self.db.refresh(row)
        return row
