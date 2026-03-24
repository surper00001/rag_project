"""
HR 场景 RAG 编排：Small-to-Big 两阶段检索入口（证据/缺口闭环）。

对应 docs/04-rag-strategy.md：
- StageA（Small）：基于主查询做 Hybrid 检索，供 LLM 先产出草案/缺口（gaps）；
- StageB（Big）：将 gaps 拼成扩展查询，增大覆盖面后再检索，供最终 JSON 生成。

本模块只做「检索侧」编排；LLM 多轮调用在 app.services.hr_* 中组合本函数。
"""
from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rag.hybrid import hybrid_retrieve
from app.core.rag.types import RetrievalResult


def _chunks_to_context(chunks: list[RetrievalResult]) -> str:
    return "\n\n".join(c.text for c in chunks if c.text)


async def retrieve_for_hr_stage_a(
    db: AsyncSession,
    *,
    tenant_id: str,
    knowledge_base_ids: list[str],
    query: str,
    final_top_k: int | None = None,
) -> tuple[str, list[RetrievalResult], dict[str, Any]]:
    """
    Small-to-Big StageA：主查询 Hybrid 检索。

    返回 (standards_context 文本, 候选片段列表, retrieval_trace)。
    """
    chunks, trace = await hybrid_retrieve(
        db,
        query,
        tenant_id=tenant_id,
        knowledge_base_ids=knowledge_base_ids,
        final_top_k=final_top_k,
    )
    trace = {**trace, "stage": "stage_a", "gaps_applied": []}
    return _chunks_to_context(chunks), chunks, trace


async def retrieve_for_hr_stage_b(
    db: AsyncSession,
    *,
    tenant_id: str,
    knowledge_base_ids: list[str],
    base_query: str,
    evidence_gaps: list[str],
    final_top_k: int | None = None,
) -> tuple[str, list[RetrievalResult], dict[str, Any]]:
    """
    Small-to-Big StageB：按证据缺口扩展查询后再 Hybrid 检索。

    evidence_gaps 来自上一阶段 LLM（criteria 缺证据、术语未命中等），拼接进查询以提高召回。
    """
    gaps = [g.strip() for g in evidence_gaps if g and str(g).strip()]
    expanded = base_query.strip()
    if gaps:
        expanded = expanded + "\n" + "\n".join(f"补充检索: {g}" for g in gaps[:8])
    chunks, trace = await hybrid_retrieve(
        db,
        expanded,
        tenant_id=tenant_id,
        knowledge_base_ids=knowledge_base_ids,
        final_top_k=final_top_k,
    )
    trace = {
        **trace,
        "stage": "stage_b",
        "gaps_applied": gaps,
        "expanded_query_preview": expanded[:500],
    }
    return _chunks_to_context(chunks), chunks, trace


def merge_retrieval_traces(stage_a: dict[str, Any], stage_b: dict[str, Any]) -> dict[str, Any]:
    """合并两阶段 trace，便于写入任务 result_preview 或日志。"""
    return {
        "stage_a": {k: v for k, v in stage_a.items() if k != "stage"},
        "stage_b": {k: v for k, v in stage_b.items() if k != "stage"},
        "small_to_big": True,
    }
