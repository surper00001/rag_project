"""检索流程：查询向量化 -> 向量检索 -> 可选重排。"""
from app.config import get_settings
from app.core.embedding import embed_query
from app.core.rag.types import RetrievalResult
from app.core.vector.store import VectorStore
from app.core.vector.pgvector_store import PgVectorStore


async def retrieve(
    query: str,
    vector_store: VectorStore | None = None,
    top_k: int | None = None,
    knowledge_base_id: str | None = None,
) -> list[RetrievalResult]:
    """对查询做向量化，在向量库中检索，返回排序后的片段列表。"""
    settings = get_settings()
    k = top_k or settings.retrieval_top_k
    store = vector_store or PgVectorStore()
    embedding = await embed_query(query)
    return await store.search(embedding, top_k=k, knowledge_base_id=knowledge_base_id)
