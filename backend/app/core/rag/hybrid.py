"""
Hybrid 检索：关键词（document_chunks ILIKE）+ 向量检索分数融合，再可选走 rerank。

对应 docs/04-rag-strategy.md「Hybrid（关键词+向量）」与融合公式：
final_score = wv * vector_score + wk * keyword_score（权重来自 Settings）。

多知识库：向量侧对每个 kb_id 分别检索后在内存去重保留较高分；关键词侧 SQL 限定 tenant_id + kb_id IN (...)。
"""
from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.embedding import embed_query
from app.core.rag.rerank import rerank
from app.core.rag.types import RetrievalResult
from app.core.vector.pgvector_store import PgVectorStore
from app.models.knowledge import DocumentChunk, KnowledgeBase, KnowledgeDocument


def _query_terms(query: str) -> list[str]:
    """从用户查询拆出若干子串用于 ILIKE；限制数量避免 SQL 过大。"""
    raw = query.replace("，", " ").replace(",", " ").split()
    terms = [t.strip() for t in raw if len(t.strip()) > 1]
    if not terms and query.strip():
        terms = [query.strip()]
    return terms[:5]


async def _keyword_search_chunks(
    db: AsyncSession,
    tenant_id: str,
    knowledge_base_ids: list[str],
    query: str,
    top_n: int,
) -> list[RetrievalResult]:
    """在租户范围内对指定 KB 的文档分块做关键词命中（ILIKE）。"""
    if not knowledge_base_ids:
        return []
    terms = _query_terms(query)
    if not terms:
        return []
    cond = or_(*[DocumentChunk.text.ilike(f"%{t}%") for t in terms])
    stmt = (
        select(DocumentChunk, KnowledgeDocument.knowledge_base_id)
        .join(KnowledgeDocument, DocumentChunk.document_id == KnowledgeDocument.id)
        .join(KnowledgeBase, KnowledgeDocument.knowledge_base_id == KnowledgeBase.id)
        .where(
            KnowledgeBase.tenant_id == tenant_id,
            KnowledgeDocument.knowledge_base_id.in_(knowledge_base_ids),
            cond,
        )
        .limit(max(top_n * 3, top_n))
    )
    r = await db.execute(stmt)
    pairs = r.all()
    out: list[RetrievalResult] = []
    for i, (row, kb_id) in enumerate(pairs):
        # 关键词侧分数：按命中顺序递减，归一到 0~1 区间便于与向量分融合
        kw_score = max(0.2, 1.0 - i * 0.05)
        vid = row.vector_id or row.id
        out.append(
            RetrievalResult(
                id=vid,
                text=row.text,
                score=kw_score,
                metadata={
                    "source": "keyword",
                    "chunk_id": row.id,
                    "knowledge_base_id": kb_id,
                },
            )
        )
    return out[:top_n]


async def _vector_search_multi_kb(
    embedding: list[float],
    knowledge_base_ids: list[str],
    top_k_per_kb: int,
) -> list[RetrievalResult]:
    """对每个知识库分别向量检索，按 vector_id 去重保留较高相似度。"""
    if not knowledge_base_ids:
        return []
    store = PgVectorStore()
    best: dict[str, RetrievalResult] = {}
    for kb in knowledge_base_ids:
        part = await store.search(
            embedding, top_k=top_k_per_kb, knowledge_base_id=kb
        )
        for p in part:
            meta = dict(p.metadata or {})
            meta.setdefault("source", "vector")
            meta["knowledge_base_id"] = meta.get("knowledge_base_id") or kb
            cur = RetrievalResult(
                id=p.id, text=p.text, score=p.score, metadata=meta
            )
            if cur.id not in best or cur.score > best[cur.id].score:
                best[cur.id] = cur
    merged = sorted(best.values(), key=lambda x: x.score, reverse=True)
    return merged[: top_k_per_kb * len(knowledge_base_ids)]


def _merge_scores(
    vector_hits: list[RetrievalResult],
    keyword_hits: list[RetrievalResult],
) -> list[RetrievalResult]:
    """按配置权重融合同一 vector id 的向量分与关键词分。"""
    settings = get_settings()
    wv = settings.hybrid_vector_weight
    wk = settings.hybrid_keyword_weight
    bucket: dict[str, dict] = {}
    for r in vector_hits:
        bucket[r.id] = {
            "text": r.text,
            "v": r.score,
            "k": 0.0,
            "meta": dict(r.metadata or {}),
        }
    for r in keyword_hits:
        if r.id not in bucket:
            bucket[r.id] = {
                "text": r.text,
                "v": 0.0,
                "k": r.score,
                "meta": dict(r.metadata or {}),
            }
        else:
            bucket[r.id]["k"] = max(bucket[r.id]["k"], r.score)
            if len(r.text) > len(bucket[r.id]["text"]):
                bucket[r.id]["text"] = r.text
    merged: list[RetrievalResult] = []
    for vid, d in bucket.items():
        final = wv * d["v"] + wk * d["k"]
        merged.append(
            RetrievalResult(id=vid, text=d["text"], score=final, metadata=d["meta"])
        )
    merged.sort(key=lambda x: x.score, reverse=True)
    return merged


async def hybrid_retrieve(
    db: AsyncSession,
    query: str,
    tenant_id: str,
    knowledge_base_ids: list[str],
    final_top_k: int | None = None,
) -> tuple[list[RetrievalResult], dict]:
    """
    执行 Hybrid 检索并可选用全局 rerank 配置精排。

    返回 (结果列表, retrieval_trace)；trace 含关键词/向量 top id 便于对齐 docs/04。
    """
    settings = get_settings()
    kn = settings.hybrid_keyword_top_n
    vn = settings.hybrid_vector_top_n
    k = final_top_k or settings.retrieval_top_k

    kw_results = await _keyword_search_chunks(
        db, tenant_id, knowledge_base_ids, query, top_n=kn
    )
    emb = await embed_query(query)
    vec_results = await _vector_search_multi_kb(emb, knowledge_base_ids, top_k_per_kb=vn)
    fused = _merge_scores(vec_results, kw_results)

    if settings.rerank_enabled:
        initial_k = max(k * 3, 20)
        fused = fused[: max(initial_k, len(fused))]
        fused = await rerank(query, fused, top_k=settings.rerank_top_k)
        k = min(k, settings.rerank_top_k)

    trace = {
        "hybrid_keyword_hit_ids": [r.id for r in kw_results[:kn]],
        "hybrid_vector_hit_ids": [r.id for r in vec_results[:vn]],
        "rerank_applied": settings.rerank_enabled,
        "fused_top_ids": [r.id for r in fused[:k]],
    }
    return fused[:k], trace
