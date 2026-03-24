"""知识库服务：文档入库 -> 分块 -> 向量化 -> 写入向量库与 PG 元数据。"""
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import get_settings
from app.core.rag.chunking import chunk_text
from app.core.embedding import embed_texts
from app.core.vector.pgvector_store import PgVectorStore
from app.models.knowledge import KnowledgeBase, KnowledgeDocument, DocumentChunk


async def create_knowledge_base(
    db: AsyncSession, name: str, tenant_id: str
) -> KnowledgeBase:
    """在指定租户下创建新知识库（tenant_id 来自 X-Tenant-Id 与成员校验）。"""
    kb = KnowledgeBase(name=name, tenant_id=tenant_id)
    db.add(kb)
    await db.flush()
    return kb


async def ingest_document(
    db: AsyncSession,
    knowledge_base_id: str,
    name: str,
    text: str,
    path: str | None = None,
) -> KnowledgeDocument:
    """对文档分块、向量化，写入 pgvector 并落 PG 元数据。"""
    chunks = chunk_text(text)
    if not chunks:
        doc = KnowledgeDocument(
            knowledge_base_id=knowledge_base_id,
            name=name,
            path=path,
            status="processed",
        )
        db.add(doc)
        await db.flush()
        return doc

    ids = [c.id for c in chunks]
    texts = [c.text for c in chunks]
    embeddings = await embed_texts(texts)
    metadatas = [
        {"knowledge_base_id": knowledge_base_id, "chunk_index": i}
        for i in range(len(chunks))
    ]

    store = PgVectorStore(session=db)
    await store.add_vectors(ids=ids, embeddings=embeddings, texts=texts, metadatas=metadatas)

    doc = KnowledgeDocument(
        knowledge_base_id=knowledge_base_id,
        name=name,
        path=path,
        status="processed",
    )
    db.add(doc)
    await db.flush()
    for i, (chunk, vid) in enumerate(zip(chunks, ids)):
        dc = DocumentChunk(
            document_id=doc.id,
            chunk_index=i,
            text=chunk.text,
            vector_id=vid,
        )
        db.add(dc)
    return doc
