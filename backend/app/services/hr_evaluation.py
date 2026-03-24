"""
简历初筛评估异步任务：解析简历文本 + Small-to-Big 检索 + 两阶段评估 LLM。

对应 docs/03、docs/04：Evidence Gating（证据不足则低置信与 missing_info_requests）。
评估结果落库 hr_evaluations。
"""
from __future__ import annotations

import json
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.db.session import async_session_maker
from app.core.hr_errors import DOCUMENT_PARSE_FAILED, JSON_SCHEMA_VIOLATION
from app.core.hr_prompts import EVAL_DRAFT_SYSTEM, EVAL_FINAL_SYSTEM
from app.core.rag.orchestrator import merge_retrieval_traces, retrieve_for_hr_stage_a, retrieve_for_hr_stage_b
from app.models.hr import HrEvaluation, HrResume
from app.services.hr_knowledge import assert_knowledge_bases_in_tenant
from app.services.hr_llm import hr_llm_json
from app.services.hr_task import hr_task_set
from app.services.tenant_scope import get_candidate_in_tenant_or_403, get_rubric_in_tenant_or_403


async def _latest_resume_for_candidate(
    db: AsyncSession, candidate_id: str, tenant_id: str
) -> HrResume | None:
    r = await db.execute(
        select(HrResume)
        .where(
            HrResume.candidate_id == candidate_id,
            HrResume.tenant_id == tenant_id,
        )
        .order_by(HrResume.created_at.desc())
        .limit(1)
    )
    return r.scalar_one_or_none()


async def _run_eval_in_session(
    db: AsyncSession,
    *,
    tenant_id: str,
    candidate_id: str,
    rubric_id: str,
    standards_kb_ids: list[str],
    resume_id: str | None,
    job_description_id: str | None,
) -> tuple[HrEvaluation, dict]:
    await get_candidate_in_tenant_or_403(db, candidate_id, tenant_id)
    rubric = await get_rubric_in_tenant_or_403(db, rubric_id, tenant_id)
    await assert_knowledge_bases_in_tenant(db, standards_kb_ids, tenant_id)

    if resume_id:
        r = await db.execute(
            select(HrResume).where(
                HrResume.id == resume_id,
                HrResume.tenant_id == tenant_id,
                HrResume.candidate_id == candidate_id,
            )
        )
        resume = r.scalar_one_or_none()
        if resume is None:
            raise ValueError(DOCUMENT_PARSE_FAILED)
    else:
        resume = await _latest_resume_for_candidate(db, candidate_id, tenant_id)
    if resume is None or not (resume.raw_text or "").strip():
        raise ValueError(DOCUMENT_PARSE_FAILED)

    resume_text = (resume.raw_text or "").strip()[:50000]
    settings = get_settings()
    base_q = f"招聘标准与评分维度: {rubric.name}\n{rubric.rubric_json[:2000]}"

    ctx_a, _, trace_a = await retrieve_for_hr_stage_a(
        db,
        tenant_id=tenant_id,
        knowledge_base_ids=standards_kb_ids,
        query=base_q,
        final_top_k=settings.retrieval_top_k,
    )

    if not settings.llm_api_key:
        ev = HrEvaluation(
            tenant_id=tenant_id,
            candidate_id=candidate_id,
            job_description_id=job_description_id,
            job_requirements_snapshot_json=None,
            rubric_id=rubric_id,
            standards_kb_ids=standards_kb_ids,
            evaluation_json=json.dumps(
                {
                    "note": "LLM 未配置",
                    "overall_score": 0,
                    "summary": "未调用模型",
                },
                ensure_ascii=False,
            ),
            overall_score=Decimal("0"),
        )
        db.add(ev)
        await db.flush()
        return ev, {"stage_a": trace_a}

    draft_user = (
        f"简历全文:\n{resume_text}\n\nRubric:\n{rubric.rubric_json}\n\n标准摘录:\n{ctx_a[:12000]}"
    )
    try:
        draft = await hr_llm_json(EVAL_DRAFT_SYSTEM, draft_user)
    except Exception as e:
        raise ValueError(f"{JSON_SCHEMA_VIOLATION}: 评估草案解析失败: {e}") from e

    gaps = draft.get("evidence_gaps") or []
    if not isinstance(gaps, list):
        gaps = []

    ctx_b, _, trace_b = await retrieve_for_hr_stage_b(
        db,
        tenant_id=tenant_id,
        knowledge_base_ids=standards_kb_ids,
        base_query=base_q,
        evidence_gaps=[str(g) for g in gaps],
        final_top_k=settings.retrieval_top_k,
    )
    trace = merge_retrieval_traces(trace_a, trace_b)

    final_user = (
        draft_user
        + f"\n\n二阶段标准摘录:\n{ctx_b[:12000]}\n\n草案:\n{json.dumps(draft, ensure_ascii=False)[:8000]}"
    )
    try:
        final = await hr_llm_json(EVAL_FINAL_SYSTEM, final_user)
    except Exception as e:
        raise ValueError(f"{JSON_SCHEMA_VIOLATION}: 终评 JSON 解析失败: {e}") from e

    ev_inner = final.get("evaluation_json")
    if not isinstance(ev_inner, dict):
        raise ValueError(JSON_SCHEMA_VIOLATION)
    overall = final.get("overall_score")
    if overall is None:
        overall = ev_inner.get("overall_score")
    try:
        overall_f = float(overall)
    except (TypeError, ValueError):
        raise ValueError(JSON_SCHEMA_VIOLATION)

    # 证据门控：优先信任模型给出的 missing_info_requests；不在服务端因格式细节强制失败

    ev = HrEvaluation(
        tenant_id=tenant_id,
        candidate_id=candidate_id,
        job_description_id=job_description_id,
        job_requirements_snapshot_json=None,
        rubric_id=rubric_id,
        standards_kb_ids=standards_kb_ids,
        evaluation_json=json.dumps(ev_inner, ensure_ascii=False),
        overall_score=Decimal(str(round(float(overall_f), 4))),
    )
    db.add(ev)
    await db.flush()
    return ev, trace


async def run_evaluation_task(
    task_id: str,
    tenant_id: str,
    *,
    candidate_id: str,
    rubric_id: str,
    standards_kb_ids: list[str],
    resume_id: str | None = None,
    job_description_id: str | None = None,
) -> None:
    try:
        await hr_task_set(
            task_id,
            status="running",
            message="解析简历与评估中",
            progress=15,
        )
        async with async_session_maker() as db:
            try:
                ev, trace = await _run_eval_in_session(
                    db,
                    tenant_id=tenant_id,
                    candidate_id=candidate_id,
                    rubric_id=rubric_id,
                    standards_kb_ids=standards_kb_ids,
                    resume_id=resume_id,
                    job_description_id=job_description_id,
                )
                await db.commit()
                preview = ev.evaluation_json[:1200] if ev.evaluation_json else ""
                await hr_task_set(
                    task_id,
                    status="done",
                    message="评估完成",
                    progress=100,
                    evaluation_id=ev.id,
                    result_preview={
                        "evaluation_id": ev.id,
                        "overall_score": float(ev.overall_score) if ev.overall_score is not None else None,
                        "evaluation_excerpt": preview,
                        "retrieval_trace": trace,
                    },
                )
            except Exception:
                await db.rollback()
                raise
    except Exception as e:
        msg = str(e)
        code = JSON_SCHEMA_VIOLATION
        hint = "可尝试补充标准库或调整 rubric 后再评估"
        if DOCUMENT_PARSE_FAILED in msg:
            code = DOCUMENT_PARSE_FAILED
            hint = "请上传可解析的简历文本或检查简历记录"
        await hr_task_set(
            task_id,
            status="failed",
            message=msg[:500],
            progress=0,
            error_code=code,
            repair_hint=hint,
        )
