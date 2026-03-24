"""
HR 业务 API（多租户 + 异步任务）。

对应 docs/03-backend-api-and-tasks.md：端点列表与任务轮询协议。
所有路由依赖 get_tenant_context（JWT + X-Tenant-Id + user_tenants 成员关系）。
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import TenantUserContext, get_db, get_tenant_context
from app.config import get_settings
from app.core.hr_errors import TENANT_FORBIDDEN
from app.core.redis_client import redis_get_json, redis_set_json
from app.models.hr import (
    HrCandidate,
    HrCandidateStatusHistory,
    HrEvaluation,
    HrResume,
    HrRubric,
)
from app.schemas.hr import (
    CandidateCreateRequest,
    CandidateOut,
    CandidateStatusRequest,
    EvaluationCreateRequest,
    EvaluationOut,
    JobDescriptionGenerateRequest,
    OkResponse,
    ResumeCreateRequest,
    ResumeOut,
    RubricCreateRequest,
    RubricPatchRequest,
    RubricOut,
    TaskAcceptedResponse,
)
from app.services.hr_evaluation import run_evaluation_task
from app.services.hr_jd import run_jd_generation_task
from app.services.hr_task import HR_TASK_KEY_PREFIX, hr_task_init_redis, new_hr_task_id
from app.services.tenant_scope import get_candidate_in_tenant_or_403, get_rubric_in_tenant_or_403

router = APIRouter(prefix="/hr", tags=["hr"])


def _iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.isoformat()


async def _current_candidate_status(
    db: AsyncSession, candidate_id: str, tenant_id: str
) -> str | None:
    r = await db.execute(
        select(HrCandidateStatusHistory)
        .where(
            HrCandidateStatusHistory.candidate_id == candidate_id,
            HrCandidateStatusHistory.tenant_id == tenant_id,
        )
        .order_by(HrCandidateStatusHistory.created_at.desc())
        .limit(1)
    )
    h = r.scalar_one_or_none()
    return h.to_status if h else None


@router.post(
    "/job-descriptions/generate",
    response_model=TaskAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="异步生成 JD",
    description="返回 task_id，轮询 GET /hr/tasks/{task_id}；完成时含 job_description_id。",
)
async def hr_generate_job_description(
    body: JobDescriptionGenerateRequest,
    db: AsyncSession = Depends(get_db),
    ctx: TenantUserContext = Depends(get_tenant_context),
):
    settings = get_settings()
    task_id = new_hr_task_id()
    init = hr_task_init_redis(task_id, ctx.tenant_id, kind="jd_generate")
    await redis_set_json(
        f"{HR_TASK_KEY_PREFIX}{task_id}",
        init,
        ttl_seconds=settings.hr_task_ttl_seconds,
    )
    asyncio.create_task(
        run_jd_generation_task(
            task_id,
            ctx.tenant_id,
            knowledge_base_ids=body.knowledge_base_ids,
            job_title=body.job_title,
            department=body.department,
            job_level=body.job_level,
            requirements_hint=body.requirements_hint,
        )
    )
    return TaskAcceptedResponse(task_id=task_id)


@router.post(
    "/rubrics",
    response_model=RubricOut,
    summary="创建 Rubric",
)
async def hr_create_rubric(
    body: RubricCreateRequest,
    db: AsyncSession = Depends(get_db),
    ctx: TenantUserContext = Depends(get_tenant_context),
):
    if body.job_description_id:
        from app.services.tenant_scope import get_jd_in_tenant_or_403

        await get_jd_in_tenant_or_403(db, body.job_description_id, ctx.tenant_id)
    row = HrRubric(
        tenant_id=ctx.tenant_id,
        name=body.name,
        rubric_json=body.rubric_json,
        job_description_id=body.job_description_id,
        pass_threshold=body.pass_threshold,
        interview_threshold=body.interview_threshold,
    )
    db.add(row)
    await db.flush()
    await db.refresh(row)
    return RubricOut(
        id=row.id,
        tenant_id=row.tenant_id,
        name=row.name,
        rubric_json=row.rubric_json,
        job_description_id=row.job_description_id,
        pass_threshold=row.pass_threshold,
        interview_threshold=row.interview_threshold,
        created_at=_iso(row.created_at) or "",
        updated_at=_iso(row.updated_at) or "",
    )


@router.get("/rubrics", response_model=list[RubricOut], summary="Rubric 列表")
async def hr_list_rubrics(
    db: AsyncSession = Depends(get_db),
    ctx: TenantUserContext = Depends(get_tenant_context),
):
    r = await db.execute(
        select(HrRubric)
        .where(HrRubric.tenant_id == ctx.tenant_id)
        .order_by(HrRubric.created_at.desc())
    )
    rows = r.scalars().all()
    return [
        RubricOut(
            id=x.id,
            tenant_id=x.tenant_id,
            name=x.name,
            rubric_json=x.rubric_json,
            job_description_id=x.job_description_id,
            pass_threshold=x.pass_threshold,
            interview_threshold=x.interview_threshold,
            created_at=_iso(x.created_at) or "",
            updated_at=_iso(x.updated_at) or "",
        )
        for x in rows
    ]


@router.patch("/rubrics/{rubric_id}", response_model=RubricOut, summary="更新 Rubric")
async def hr_patch_rubric(
    rubric_id: str,
    body: RubricPatchRequest,
    db: AsyncSession = Depends(get_db),
    ctx: TenantUserContext = Depends(get_tenant_context),
):
    row = await get_rubric_in_tenant_or_403(db, rubric_id, ctx.tenant_id)
    if body.job_description_id is not None:
        if body.job_description_id:
            from app.services.tenant_scope import get_jd_in_tenant_or_403

            await get_jd_in_tenant_or_403(db, body.job_description_id, ctx.tenant_id)
        row.job_description_id = body.job_description_id
    if body.name is not None:
        row.name = body.name
    if body.rubric_json is not None:
        row.rubric_json = body.rubric_json
    if body.pass_threshold is not None:
        row.pass_threshold = body.pass_threshold
    if body.interview_threshold is not None:
        row.interview_threshold = body.interview_threshold
    await db.flush()
    await db.refresh(row)
    return RubricOut(
        id=row.id,
        tenant_id=row.tenant_id,
        name=row.name,
        rubric_json=row.rubric_json,
        job_description_id=row.job_description_id,
        pass_threshold=row.pass_threshold,
        interview_threshold=row.interview_threshold,
        created_at=_iso(row.created_at) or "",
        updated_at=_iso(row.updated_at) or "",
    )


@router.post("/candidates", response_model=CandidateOut, summary="创建候选人")
async def hr_create_candidate(
    body: CandidateCreateRequest,
    db: AsyncSession = Depends(get_db),
    ctx: TenantUserContext = Depends(get_tenant_context),
):
    c = HrCandidate(
        tenant_id=ctx.tenant_id,
        name=body.name,
        email=body.email,
        phone=body.phone,
        source=body.source,
    )
    db.add(c)
    await db.flush()
    await db.refresh(c)
    return CandidateOut(
        id=c.id,
        tenant_id=c.tenant_id,
        name=c.name,
        email=c.email,
        phone=c.phone,
        source=c.source,
        created_at=_iso(c.created_at) or "",
        current_status=await _current_candidate_status(db, c.id, ctx.tenant_id),
    )


@router.get("/candidates", response_model=list[CandidateOut], summary="候选人列表")
async def hr_list_candidates(
    db: AsyncSession = Depends(get_db),
    ctx: TenantUserContext = Depends(get_tenant_context),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    r = await db.execute(
        select(HrCandidate)
        .where(HrCandidate.tenant_id == ctx.tenant_id)
        .order_by(HrCandidate.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = r.scalars().all()
    out: list[CandidateOut] = []
    for c in rows:
        out.append(
            CandidateOut(
                id=c.id,
                tenant_id=c.tenant_id,
                name=c.name,
                email=c.email,
                phone=c.phone,
                source=c.source,
                created_at=_iso(c.created_at) or "",
                current_status=await _current_candidate_status(db, c.id, ctx.tenant_id),
            )
        )
    return out


@router.get("/candidates/{candidate_id}", response_model=CandidateOut, summary="候选人详情")
async def hr_get_candidate(
    candidate_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: TenantUserContext = Depends(get_tenant_context),
):
    c = await get_candidate_in_tenant_or_403(db, candidate_id, ctx.tenant_id)
    return CandidateOut(
        id=c.id,
        tenant_id=c.tenant_id,
        name=c.name,
        email=c.email,
        phone=c.phone,
        source=c.source,
        created_at=_iso(c.created_at) or "",
        current_status=await _current_candidate_status(db, c.id, ctx.tenant_id),
    )


@router.post(
    "/candidates/{candidate_id}/resumes",
    response_model=ResumeOut,
    summary="为候选人添加简历文本",
    description="MVP：直接提交解析后的 raw_text；文件解析可走知识库同款 parser 由前端或后续端点扩展。",
)
async def hr_create_resume(
    candidate_id: str,
    body: ResumeCreateRequest,
    db: AsyncSession = Depends(get_db),
    ctx: TenantUserContext = Depends(get_tenant_context),
):
    await get_candidate_in_tenant_or_403(db, candidate_id, ctx.tenant_id)
    res = HrResume(
        tenant_id=ctx.tenant_id,
        candidate_id=candidate_id,
        filename=body.filename,
        raw_text=body.raw_text,
        parsed_at=datetime.now(timezone.utc),
        parse_error=None,
    )
    db.add(res)
    await db.flush()
    await db.refresh(res)
    return ResumeOut(
        id=res.id,
        candidate_id=res.candidate_id,
        filename=res.filename,
        raw_text=res.raw_text,
        parse_error=res.parse_error,
        parsed_at=_iso(res.parsed_at),
        created_at=_iso(res.created_at) or "",
    )


@router.post(
    "/candidates/{candidate_id}/evaluations",
    response_model=TaskAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="异步简历评估",
)
async def hr_create_evaluation(
    candidate_id: str,
    body: EvaluationCreateRequest,
    db: AsyncSession = Depends(get_db),
    ctx: TenantUserContext = Depends(get_tenant_context),
):
    await get_candidate_in_tenant_or_403(db, candidate_id, ctx.tenant_id)
    await get_rubric_in_tenant_or_403(db, body.rubric_id, ctx.tenant_id)
    if body.job_description_id:
        from app.services.tenant_scope import get_jd_in_tenant_or_403

        await get_jd_in_tenant_or_403(db, body.job_description_id, ctx.tenant_id)
    if body.resume_id:
        from app.services.tenant_scope import get_resume_in_tenant_or_403

        res = await get_resume_in_tenant_or_403(db, body.resume_id, ctx.tenant_id)
        if res.candidate_id != candidate_id:
            raise HTTPException(status_code=403, detail=TENANT_FORBIDDEN)

    settings = get_settings()
    task_id = new_hr_task_id()
    init = hr_task_init_redis(task_id, ctx.tenant_id, kind="resume_evaluate")
    await redis_set_json(
        f"{HR_TASK_KEY_PREFIX}{task_id}",
        init,
        ttl_seconds=settings.hr_task_ttl_seconds,
    )
    asyncio.create_task(
        run_evaluation_task(
            task_id,
            ctx.tenant_id,
            candidate_id=candidate_id,
            rubric_id=body.rubric_id,
            standards_kb_ids=body.standards_kb_ids,
            resume_id=body.resume_id,
            job_description_id=body.job_description_id,
        )
    )
    return TaskAcceptedResponse(task_id=task_id)


@router.get(
    "/candidates/{candidate_id}/evaluations",
    response_model=list[EvaluationOut],
    summary="候选人评估列表",
)
async def hr_list_evaluations(
    candidate_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: TenantUserContext = Depends(get_tenant_context),
):
    await get_candidate_in_tenant_or_403(db, candidate_id, ctx.tenant_id)
    r = await db.execute(
        select(HrEvaluation)
        .where(
            HrEvaluation.candidate_id == candidate_id,
            HrEvaluation.tenant_id == ctx.tenant_id,
        )
        .order_by(HrEvaluation.created_at.desc())
    )
    rows = r.scalars().all()
    return [
        EvaluationOut(
            id=e.id,
            candidate_id=e.candidate_id,
            rubric_id=e.rubric_id,
            job_description_id=e.job_description_id,
            standards_kb_ids=e.standards_kb_ids,
            evaluation_json=e.evaluation_json,
            overall_score=e.overall_score,
            created_at=_iso(e.created_at) or "",
        )
        for e in rows
    ]


@router.post(
    "/candidates/{candidate_id}/status",
    response_model=OkResponse,
    summary="候选人状态流转",
)
async def hr_candidate_status(
    candidate_id: str,
    body: CandidateStatusRequest,
    db: AsyncSession = Depends(get_db),
    ctx: TenantUserContext = Depends(get_tenant_context),
):
    await get_candidate_in_tenant_or_403(db, candidate_id, ctx.tenant_id)
    from_status = body.from_status
    if from_status is None:
        from_status = await _current_candidate_status(db, candidate_id, ctx.tenant_id) or "new"
    hist = HrCandidateStatusHistory(
        tenant_id=ctx.tenant_id,
        candidate_id=candidate_id,
        from_status=from_status,
        to_status=body.to_status,
        note=body.note,
    )
    db.add(hist)
    await db.flush()
    return OkResponse(ok=True)


@router.get(
    "/tasks/{task_id}",
    summary="查询 HR 异步任务",
    description="协议见 docs/03：pending/running/done/failed，失败含 error_code、repair_hint。",
)
async def hr_get_task(
    task_id: str,
    ctx: TenantUserContext = Depends(get_tenant_context),
):
    data = await redis_get_json(f"{HR_TASK_KEY_PREFIX}{task_id}")
    if data is None:
        raise HTTPException(status_code=404, detail="任务不存在或已过期")
    if data.get("tenant_id") != ctx.tenant_id:
        raise HTTPException(status_code=403, detail=TENANT_FORBIDDEN)
    return data
