"""RAG 服务：对检索模块的封装，返回接口用 Chunk 结构。"""
from app.core.rag.retrieval import retrieve
from app.core.rag.types import RetrievalResult
from app.schemas.rag import RAGChunk


async def rag_query(
    query: str,
    top_k: int = 5,
    knowledge_base_id: str | None = None,
) -> list[RAGChunk]:
    """执行 RAG 检索并转换为 RAGChunk 列表返回。"""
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
