"""HR 流程中校验知识库 ID 是否全部属于当前租户。"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.knowledge import KnowledgeBase


async def assert_knowledge_bases_in_tenant(
    db: AsyncSession, knowledge_base_ids: list[str], tenant_id: str
) -> None:
    """若任一 ID 不存在或不属于该租户，抛出 ValueError。"""
    if not knowledge_base_ids:
        raise ValueError("knowledge_base_ids 不能为空")
    uniq = list(dict.fromkeys(knowledge_base_ids))
    r = await db.execute(
        select(KnowledgeBase).where(
            KnowledgeBase.id.in_(uniq),
            KnowledgeBase.tenant_id == tenant_id,
        )
    )
    rows = r.scalars().all()
    if len(rows) != len(uniq):
        raise ValueError("存在无效知识库或无权访问（租户不匹配）")
