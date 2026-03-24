"""异步入库任务：按阶段更新 Redis 状态，供前端轮询。

创建任务时应在 Redis 初始 payload 中写入 knowledge_base_id、tenant_id；
后台 run 启动时二次校验 KB 归属，防止伪造 task 参数写入他租数据（见计划「ingest 二次校验」）。
"""
from __future__ import annotations

import asyncio
import uuid
from typing import Any

from sqlalchemy import select

from app.config import get_settings
from app.core.db.session import async_session_maker
from app.core.hr_errors import TENANT_FORBIDDEN
from app.core.redis_client import redis_get_json, redis_set_json
from app.models.knowledge import KnowledgeBase
from app.services.knowledge_base import ingest_document

INGEST_TASK_KEY_PREFIX = "ingest:task:"


async def _set_task_status(
    task_id: str,
    status: str,
    message: str,
    progress: int | None = None,
    document_id: str | None = None,
    error: str | None = None,
) -> None:
    """合并更新 Redis 任务状态，保留 tenant_id、knowledge_base_id 等初始字段。"""
    settings = get_settings()
    ttl = settings.ingest_task_ttl_seconds
    key = f"{INGEST_TASK_KEY_PREFIX}{task_id}"
    existing = await redis_get_json(key) or {}
    payload: dict[str, Any] = {
        **existing,
        "task_id": task_id,
        "status": status,
        "message": message,
    }
    if progress is not None:
        payload["progress"] = progress
    if document_id is not None:
        payload["document_id"] = document_id
    if error is not None:
        payload["error"] = error
    await redis_set_json(key, payload, ttl_seconds=ttl)


async def run_ingest_task(
    task_id: str,
    knowledge_base_id: str,
    tenant_id: str,
    name: str,
    text: str,
    path: str | None = None,
) -> None:
    """
    在后台执行入库：分块 -> 向量化 -> 写向量库与 PG。
    按阶段更新 Redis 中的任务状态，便于前端轮询。
    """
    try:
        await _set_task_status(task_id, "chunking", "解析完成，正在分块", progress=10)
        async with async_session_maker() as db:
            try:
                r = await db.execute(
                    select(KnowledgeBase).where(KnowledgeBase.id == knowledge_base_id)
                )
                kb = r.scalar_one_or_none()
                if kb is None or kb.tenant_id != tenant_id:
                    await _set_task_status(
                        task_id,
                        "failed",
                        "知识库不存在或无权访问",
                        error=TENANT_FORBIDDEN,
                    )
                    return
                doc = await ingest_document(
                    db,
                    knowledge_base_id=knowledge_base_id,
                    name=name,
                    text=text,
                    path=path,
                )
                await db.commit()
                await _set_task_status(
                    task_id, "done", "入库完成", progress=100, document_id=doc.id
                )
            except Exception:
                await db.rollback()
                raise
    except Exception as e:
        await _set_task_status(
            task_id,
            "failed",
            "入库失败",
            error=str(e),
        )


def schedule_ingest_task(
    knowledge_base_id: str,
    tenant_id: str,
    name: str,
    text: str,
    path: str | None = None,
) -> str:
    """
    创建异步入库任务并返回 task_id。
    在后台启动 run_ingest_task，不阻塞当前请求。
    """
    task_id = str(uuid.uuid4())
    asyncio.create_task(
        run_ingest_task(
            task_id=task_id,
            knowledge_base_id=knowledge_base_id,
            tenant_id=tenant_id,
            name=name,
            text=text,
            path=path,
        )
    )
    return task_id
