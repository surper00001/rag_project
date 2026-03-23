"""
RAG 重排序：向量检索后可选用 reranker 精排，提升返回片段与 query 的相关性。
当前未配置外部 reranker 时仅按 score 降序截断；后续可在此接入 BGE/Cohere 等 API。
"""
from app.config import get_settings
from app.core.rag.types import RetrievalResult


async def rerank(
    query: str,
    results: list[RetrievalResult],
    top_k: int | None = None,
) -> list[RetrievalResult]:
    """
    对检索结果重排序并截断为 top_k 条。
    若配置了 rerank_model_or_url 可在此接入外部 reranker（如 BGE、Cohere）；
    未配置时仅按向量检索的 score 降序取前 k。
    """
    settings = get_settings()
    k = top_k if top_k is not None else settings.rerank_top_k
    if not results:
        return []

    if not settings.rerank_enabled or not settings.rerank_model_or_url:
        sorted_results = sorted(results, key=lambda r: r.score, reverse=True)
        return sorted_results[:k]

    # 占位：接入外部 reranker API 时在此调用，按新分数排序后返回 top_k
    sorted_results = sorted(results, key=lambda r: r.score, reverse=True)
    return sorted_results[:k]
