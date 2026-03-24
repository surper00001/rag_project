"""
租户作用域校验：在写入 / 读取 HR 与知识库资源前断言 tenant_id 一致。

对应 docs/01-tenant-and-data-model.md「访问校验规则」。
跨租户访问统一抛 403 + TENANT_FORBIDDEN（而非 404），便于客户端区分「不存在」与「无权」；
若产品要求隐藏存在性，可改为 404，此处代码集中在此模块调整。
"""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.hr_errors import TENANT_FORBIDDEN
from app.models.hr import (
    HrCandidate,
    HrJobDescription,
    HrRubric,
    HrResume,
)
from app.models.knowledge import KnowledgeBase


def _forbidden() -> None:
    raise HTTPException(status_code=403, detail=TENANT_FORBIDDEN)


async def get_kb_in_tenant_or_403(
    db: AsyncSession, knowledge_base_id: str, tenant_id: str
) -> KnowledgeBase:
    """按 id 与 tenant_id 加载知识库；不存在或不属于该租户则 403。"""
    r = await db.execute(
        select(KnowledgeBase).where(
            KnowledgeBase.id == knowledge_base_id,
            KnowledgeBase.tenant_id == tenant_id,
        )
    )
    kb = r.scalar_one_or_none()
    if kb is None:
        _forbidden()
    return kb


async def get_jd_in_tenant_or_403(
    db: AsyncSession, job_description_id: str, tenant_id: str
) -> HrJobDescription:
    r = await db.execute(
        select(HrJobDescription).where(
            HrJobDescription.id == job_description_id,
            HrJobDescription.tenant_id == tenant_id,
        )
    )
    row = r.scalar_one_or_none()
    if row is None:
        _forbidden()
    return row


async def get_rubric_in_tenant_or_403(
    db: AsyncSession, rubric_id: str, tenant_id: str
) -> HrRubric:
    r = await db.execute(
        select(HrRubric).where(
            HrRubric.id == rubric_id,
            HrRubric.tenant_id == tenant_id,
        )
    )
    row = r.scalar_one_or_none()
    if row is None:
        _forbidden()
    return row


async def get_candidate_in_tenant_or_403(
    db: AsyncSession, candidate_id: str, tenant_id: str
) -> HrCandidate:
    r = await db.execute(
        select(HrCandidate).where(
            HrCandidate.id == candidate_id,
            HrCandidate.tenant_id == tenant_id,
        )
    )
    row = r.scalar_one_or_none()
    if row is None:
        _forbidden()
    return row


async def get_resume_in_tenant_or_403(
    db: AsyncSession, resume_id: str, tenant_id: str
) -> HrResume:
    r = await db.execute(
        select(HrResume).where(
            HrResume.id == resume_id,
            HrResume.tenant_id == tenant_id,
        )
    )
    row = r.scalar_one_or_none()
    if row is None:
        _forbidden()
    return row
