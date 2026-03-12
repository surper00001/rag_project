"""基于 pgvector 的 VectorStore 实现。"""
from sqlalchemy import text, select
from sqlalchemy.ext.asyncio import AsyncSession
from pgvector.sqlalchemy import Vector
from sqlalchemy import String, Text, Integer
from sqlalchemy.orm import Mapped, mapped_column
import json
import uuid

from app.core.db.base import Base
from app.core.db.session import async_session_maker
from app.core.rag.types import RetrievalResult
from app.core.vector.store import VectorStore


# 向量维度（与 embedding 模型一致，如 text-embedding-v2）
EMBEDDING_DIM = 1536


class EmbeddingVector(Base):
    """存储向量与元数据的表，依赖 pgvector 扩展。"""
    __tablename__ = "embedding_vectors"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    embedding: Mapped[list] = mapped_column(Vector(EMBEDDING_DIM))
    text: Mapped[str] = mapped_column(Text)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)


class PgVectorStore(VectorStore):
    """使用 PostgreSQL + pgvector 的向量存储。"""

    def __init__(self, session: AsyncSession | None = None):
        """可选传入已有 session，否则内部按需创建。"""
        self._session = session

    async def add_vectors(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        texts: list[str],
        metadatas: list[dict] | None = None,
    ) -> None:
        """批量写入向量到 embedding_vectors 表。"""
        metadatas = metadatas or [{}] * len(ids)
        if self._session:
            await self._add_vectors_impl(self._session, ids, embeddings, texts, metadatas)
            return
        async with async_session_maker() as session:
            await self._add_vectors_impl(session, ids, embeddings, texts, metadatas)
            await session.commit()

    async def _add_vectors_impl(
        self,
        session: AsyncSession,
        ids: list[str],
        embeddings: list[list[float]],
        texts: list[str],
        metadatas: list[dict],
    ) -> None:
        for vid, emb, txt, meta in zip(ids, embeddings, texts, metadatas):
            meta_json = json.dumps(meta) if meta else None
            await session.execute(
                text(
                    """
                    INSERT INTO embedding_vectors (id, embedding, text, metadata_json)
                    VALUES (:id, CAST(:embedding AS vector), :text, :metadata_json)
                    ON CONFLICT (id) DO UPDATE SET embedding = EXCLUDED.embedding, text = EXCLUDED.text, metadata_json = EXCLUDED.metadata_json
                    """
                ),
                {
                    "id": vid,
                    "embedding": "[" + ",".join(str(x) for x in emb) + "]",
                    "text": txt,
                    "metadata_json": meta_json,
                },
            )

    async def search(
        self,
        embedding: list[float],
        top_k: int = 5,
        knowledge_base_id: str | None = None,
    ) -> list[RetrievalResult]:
        if self._session:
            return await self._search_impl(self._session, embedding, top_k, knowledge_base_id)
        async with async_session_maker() as session:
            return await self._search_impl(session, embedding, top_k, knowledge_base_id)

    async def _search_impl(
        self,
        session: AsyncSession,
        embedding: list[float],
        top_k: int,
        knowledge_base_id: str | None,
    ) -> list[RetrievalResult]:
        emb_str = "[" + ",".join(str(x) for x in embedding) + "]"
        if knowledge_base_id:
            q = text("""
                SELECT id, text, metadata_json, 1 - (embedding <=> CAST(:emb AS vector)) AS score
                FROM embedding_vectors
                WHERE metadata_json IS NOT NULL AND metadata_json::jsonb->>'knowledge_base_id' = :kb_id
                ORDER BY embedding <=> CAST(:emb2 AS vector)
                LIMIT :top_k
            """)
            r = await session.execute(
                q,
                {"emb": emb_str, "emb2": emb_str, "kb_id": knowledge_base_id, "top_k": top_k},
            )
        else:
            r = await session.execute(
                text("""
                    SELECT id, text, metadata_json, 1 - (embedding <=> CAST(:emb AS vector)) AS score
                    FROM embedding_vectors
                    ORDER BY embedding <=> CAST(:emb AS vector)
                    LIMIT :top_k
                """),
                {"emb": emb_str, "top_k": top_k},
            )
        rows = r.fetchall()
        return [
            RetrievalResult(
                id=row[0],
                text=row[1],
                score=float(row[3]),
                metadata=json.loads(row[2]) if row[2] else None,
            )
            for row in rows
        ]
