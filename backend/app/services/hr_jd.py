"""
JD（岗位描述）异步生成：Small-to-Big 检索编排 + 两阶段 LLM JSON。

对应 docs/03、docs/04：Hybrid 两阶段检索 + 结构化 dj_json 落库 hr_job_descriptions。
未配置 LLM 时仍写入占位 JSON，便于本地联调（任务状态 done，结果中含说明字段）。
"""
from __future__ import annotations

import json

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.db.session import async_session_maker
from app.core.hr_errors import JSON_SCHEMA_VIOLATION
from app.core.hr_prompts import JD_FINAL_SYSTEM, JD_OUTLINE_SYSTEM
from app.core.rag.orchestrator import (
    merge_retrieval_traces,
    retrieve_for_hr_stage_a,
    retrieve_for_hr_stage_b,
)
from app.models.hr import HrJobDescription
from app.services.hr_knowledge import assert_knowledge_bases_in_tenant
from app.services.hr_llm import hr_llm_json
from app.services.hr_task import hr_task_set


async def _generate_jd_in_session(
    db: AsyncSession,
    *,
    tenant_id: str,
    knowledge_base_ids: list[str],
    job_title: str | None,
    department: str | None,
    job_level: str | None,
    requirements_hint: str | None,
) -> tuple[HrJobDescription, dict]:
    await assert_knowledge_bases_in_tenant(db, knowledge_base_ids, tenant_id)
    settings = get_settings()
    base_q = " ".join(
        x
        for x in [job_title or "", department or "", job_level or "", requirements_hint or ""]
        if x
    )
    if not base_q.strip():
        base_q = "岗位职责与任职要求"

    ctx_a, _chunks_a, trace_a = await retrieve_for_hr_stage_a(
        db,
        tenant_id=tenant_id,
        knowledge_base_ids=knowledge_base_ids,
        query=base_q,
        final_top_k=settings.retrieval_top_k,
    )

    preview_trace = {"stage_a": trace_a}

    if not settings.llm_api_key:
        jd_row = HrJobDescription(
            tenant_id=tenant_id,
            job_title=job_title,
            department=department,
            job_level=job_level,
            input_payload_json=json.dumps(
                {
                    "job_title": job_title,
                    "department": department,
                    "job_level": job_level,
                    "requirements_hint": requirements_hint,
                    "knowledge_base_ids": knowledge_base_ids,
                },
                ensure_ascii=False,
            ),
            dj_json=json.dumps(
                {
                    "job_title": job_title,
                    "note": "LLM 未配置，未调用模型",
                    "standards_excerpt_chars": len(ctx_a),
                },
                ensure_ascii=False,
            ),
            dj_text=None,
            version=1,
        )
        db.add(jd_row)
        await db.flush()
        return jd_row, preview_trace

    user_outline = (
        f"岗位标题: {job_title or '未填'}\n"
        f"部门: {department or '未填'}\n"
        f"职级: {job_level or '未填'}\n"
        f"补充要求: {requirements_hint or '无'}\n\n"
        f"知识库相关摘录:\n{ctx_a[:12000]}"
    )
    try:
        outline_obj = await hr_llm_json(JD_OUTLINE_SYSTEM, user_outline)
    except Exception as e:
        raise ValueError(f"{JSON_SCHEMA_VIOLATION}: 大纲 JSON 解析失败: {e}") from e

    gaps = outline_obj.get("evidence_gaps") or []
    if not isinstance(gaps, list):
        gaps = []

    ctx_b, _chunks_b, trace_b = await retrieve_for_hr_stage_b(
        db,
        tenant_id=tenant_id,
        knowledge_base_ids=knowledge_base_ids,
        base_query=base_q,
        evidence_gaps=[str(g) for g in gaps],
        final_top_k=settings.retrieval_top_k,
    )
    preview_trace = merge_retrieval_traces(trace_a, trace_b)

    user_final = (
        user_outline
        + f"\n\n二阶段补充摘录:\n{ctx_b[:12000]}\n\n草案 outline:\n{json.dumps(outline_obj.get('outline', []), ensure_ascii=False)}"
    )
    try:
        final_obj = await hr_llm_json(JD_FINAL_SYSTEM, user_final)
    except Exception as e:
        raise ValueError(f"{JSON_SCHEMA_VIOLATION}: 终稿 JSON 解析失败: {e}") from e

    dj_inner = final_obj.get("dj_json")
    if not isinstance(dj_inner, dict):
        raise ValueError(JSON_SCHEMA_VIOLATION)
    dj_text = final_obj.get("dj_text")
    if not isinstance(dj_text, str):
        dj_text = json.dumps(dj_inner, ensure_ascii=False)

    # 证据门控：低置信时建议模型输出 missing_info_requests；未输出不强制失败（减少误杀），由前端展示 confidence

    jd_row = HrJobDescription(
        tenant_id=tenant_id,
        job_title=job_title,
        department=department,
        job_level=job_level,
        input_payload_json=json.dumps(
            {
                "job_title": job_title,
                "department": department,
                "job_level": job_level,
                "requirements_hint": requirements_hint,
                "knowledge_base_ids": knowledge_base_ids,
            },
            ensure_ascii=False,
        ),
        dj_json=json.dumps(dj_inner, ensure_ascii=False),
        dj_text=dj_text,
        version=1,
    )
    db.add(jd_row)
    await db.flush()
    return jd_row, preview_trace


async def run_jd_generation_task(
    task_id: str,
    tenant_id: str,
    *,
    knowledge_base_ids: list[str],
    job_title: str | None = None,
    department: str | None = None,
    job_level: str | None = None,
    requirements_hint: str | None = None,
) -> None:
    """后台任务入口：更新 Redis 状态并落库 hr_job_descriptions。"""
    try:
        await hr_task_set(
            task_id,
            status="running",
            message="检索与生成中",
            progress=20,
        )
        async with async_session_maker() as db:
            try:
                jd, trace = await _generate_jd_in_session(
                    db,
                    tenant_id=tenant_id,
                    knowledge_base_ids=knowledge_base_ids,
                    job_title=job_title,
                    department=department,
                    job_level=job_level,
                    requirements_hint=requirements_hint,
                )
                await db.commit()
                await hr_task_set(
                    task_id,
                    status="done",
                    message="JD 生成完成",
                    progress=100,
                    job_description_id=jd.id,
                    result_preview={
                        "job_description_id": jd.id,
                        "job_title": jd.job_title,
                        "retrieval_trace": trace,
                    },
                )
            except Exception:
                await db.rollback()
                raise
    except Exception as e:
        msg = str(e)
        code = JSON_SCHEMA_VIOLATION
        hint = "请检查提示词或缩小生成范围后重试"
        if "租户" in msg or "知识库" in msg:
            code = "TENANT_FORBIDDEN"
            hint = "确认知识库属于当前租户"
        elif "LLM_NOT_CONFIGURED" in msg:
            code = "LLM_NOT_CONFIGURED"
            hint = "配置 LLM_API_KEY 后重试"
        await hr_task_set(
            task_id,
            status="failed",
            message=msg[:500],
            progress=0,
            error_code=code,
            repair_hint=hint,
        )
