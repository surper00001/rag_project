"""
RAG 服务：对 core.rag.retrieval 的封装，将检索结果转为 API 使用的 RAGChunk 结构。
供对话链与 POST /api/v1/rag/query 使用。
"""
from app.core.rag.retrieval import retrieve
from app.core.rag.types import RetrievalResult
from app.schemas.rag import RAGChunk


async def rag_query(
    query: str,
    top_k: int = 5,
    knowledge_base_id: str | None = None,
) -> list[RAGChunk]:
    """执行检索（向量检索 + 可选 rerank），并转为 RAGChunk 列表返回。"""
    results: list[RetrievalResult] = await retrieve(
        query=query,
        top_k=top_k,
        knowledge_base_id=knowledge_base_id,
    )
    return [
        RAGChunk(
            id=r.id,
            text=r.text,
            score=r.score,
            metadata=r.metadata,
        )
        for r in results
    ]
