"""向量存储接口：写入向量、按向量检索。"""
from abc import ABC, abstractmethod
from app.core.rag.types import RetrievalResult


class VectorStore(ABC):
    """向量库抽象，可对接 pgvector、Milvus 等。"""

    @abstractmethod
    async def add_vectors(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        texts: list[str],
        metadatas: list[dict] | None = None,
    ) -> None:
        """写入向量及可选元数据（如 knowledge_base_id、chunk_id）。"""
        ...

    @abstractmethod
    async def search(
        self,
        embedding: list[float],
        top_k: int = 5,
        knowledge_base_id: str | None = None,
    ) -> list[RetrievalResult]:
        """按向量相似度检索；可限定知识库 ID。"""
        ...
