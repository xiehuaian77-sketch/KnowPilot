"""Knowledge bases persist, accept a document, and show up as a chat citation.

Runs against PostgreSQL + pgvector when one is reachable (CI provides it)
and skips on machines without a database.
"""

import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.services.knowledge_base import KnowledgeBaseService
from app.services.rag.config import EmbeddingsConfig, RAGSettings
from app.services.rag.retrieval import RetrievalService
from app.services.rag.vectorstore import PgVectorStore


def _db_available() -> bool:
    engine = create_engine(settings.DATABASE_URL_SYNC, connect_args={"connect_timeout": 3})
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except OperationalError:
        return False
    finally:
        engine.dispose()


pytestmark = pytest.mark.skipif(not _db_available(), reason="PostgreSQL is not reachable")


class _SameVectorEmbedder:
    """Every text maps to the same vector, so a search always hits the stored chunk."""

    dim = 8

    def embed_queries(self, texts: list[str]) -> list[list[float]]:
        return [[1.0] * self.dim for _ in texts]

    def embed_query(self, query: str) -> list[float]:
        return self.embed_queries([query])[0]

    def embed_document(self, document):
        return self.embed_queries([page.chunk_content for page in document.chunked_pages or []])

    def warmup(self) -> None:
        return None


@pytest.fixture
async def db_session():
    engine = create_async_engine(settings.DATABASE_URL)
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()


def _rag_settings() -> RAGSettings:
    return RAGSettings(embeddings_config=EmbeddingsConfig(model="test-embed", dim=8))


@pytest.mark.anyio
async def test_admin_can_manage_a_knowledge_base_and_cite_it(db_session):
    from alembic.config import Config

    from alembic import command

    command.upgrade(Config("alembic.ini"), "head")

    service = KnowledgeBaseService(db_session)
    created = await service.create(name="政策手册", description="退款说明", owner_id=None)
    listed = await service.list_all()
    assert any(kb.id == created.id and count == 0 for kb, count in listed)

    filename = "refund.md"
    body = "KnowPilot refunds are described in section 3 of the handbook."
    row = await service.ingest_text(
        kb=created,
        filename=filename,
        text=body,
        embedder=_SameVectorEmbedder(),
        rag_settings=_rag_settings(),
    )
    assert row.chunk_count >= 1
    assert row.knowledge_base_id == created.id

    rag_settings = _rag_settings()
    store = PgVectorStore(settings=rag_settings, embedding_service=_SameVectorEmbedder())  # type: ignore[arg-type]
    try:
        retrieval = RetrievalService(store, rag_settings)
        hits = await retrieval.retrieve(
            query="where is the refund policy",
            collection_name=created.collection_name,
            limit=3,
        )
    finally:
        await store.aclose()

    from app.agents.tools.rag_tool import _format_results

    cited = _format_results(hits)
    assert filename in cited
    assert "[1]" in cited
    assert "section 3" in cited

    await service.delete(
        created, store=PgVectorStore(settings=rag_settings, embedding_service=_SameVectorEmbedder())
    )  # type: ignore[arg-type]
    remaining = await service.list_all()
    assert all(kb.id != created.id for kb, _count in remaining)


@pytest.mark.anyio
async def test_chat_tool_searches_persisted_knowledge_bases(db_session, monkeypatch):
    from alembic.config import Config

    from alembic import command
    from app.agents.tools.rag_tool import search_knowledge_base

    command.upgrade(Config("alembic.ini"), "head")
    service = KnowledgeBaseService(db_session)
    kb = await service.create(name=f"kb{uuid.uuid4().hex[:6]}", description=None, owner_id=None)
    await service.ingest_text(
        kb=kb,
        filename="guide.txt",
        text="KnowPilot cites guide.txt when answering from the knowledge base.",
        embedder=_SameVectorEmbedder(),
        rag_settings=_rag_settings(),
    )

    rag_settings = _rag_settings()
    store = PgVectorStore(settings=rag_settings, embedding_service=_SameVectorEmbedder())  # type: ignore[arg-type]
    monkeypatch.setattr(
        "app.agents.tools.rag_tool.get_retrieval_service",
        lambda: RetrievalService(store, rag_settings),
    )
    try:
        answer = await search_knowledge_base(
            "what does the guide say", collection=kb.collection_name
        )
    finally:
        await store.aclose()
        await service.delete(kb)

    assert "guide.txt" in answer
    assert "[1]" in answer
