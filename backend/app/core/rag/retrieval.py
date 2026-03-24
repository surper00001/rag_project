"""
检索流程：查询文本 -> 向量化 -> 向量库检索 -> 可选重排序（rerank）-> 返回 top_k 片段。
供 RAG 服务与对话链使用。

HR / 多 KB 场景请优先使用 app.core.rag.hybrid.hybrid_retrieve 与 orchestrator（docs/04：Hybrid + Small-to-Big）。
"""
from app.config import get_settings
from app.core.embedding import embed_query
from app.core.rag.types import RetrievalResult
from app.core.rag.rerank import rerank
from app.core.vector.store import VectorStore
from app.core.vector.pgvector_store import PgVectorStore


async def retrieve(
    query: str,
    vector_store: VectorStore | None = None,
    top_k: int | None = None,
    knowledge_base_id: str | None = None,
) -> list[RetrievalResult]:
    """
    对查询做向量化，在向量库中检索；若开启 rerank 则先多取一些再重排取 top_k，否则直接取 top_k。
    """
    settings = get_settings()
    store = vector_store or PgVectorStore()
    embedding = await embed_query(query)

    if settings.rerank_enabled:
        # 先多检一些，再交给 rerank 精排
        initial_k = max(settings.retrieval_top_k * 3, 20)
        results = await store.search(
            embedding, top_k=initial_k, knowledge_base_id=knowledge_base_id
        )
        return await rerank(query, results, top_k=settings.rerank_top_k)
    k = top_k or settings.retrieval_top_k
    return await store.search(embedding, top_k=k, knowledge_base_id=knowledge_base_id)
