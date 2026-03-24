"""
HR 异步任务状态（Redis），协议对齐 docs/03-backend-api-and-tasks.md。

状态：pending / running / done / failed；失败时携带 error_code、repair_hint；
成功时可带 job_description_id、evaluation_id、result_preview。
与 ingest 任务类似，使用 JSON 合并更新以保留创建时写入的 tenant_id 等字段。
"""
from __future__ import annotations

import uuid
from typing import Any

from app.config import get_settings
from app.core.redis_client import redis_get_json, redis_set_json

HR_TASK_KEY_PREFIX = "hr:task:"


async def hr_task_set(
    task_id: str,
    *,
    status: str,
    message: str,
    progress: int | None = None,
    tenant_id: str | None = None,
    error_code: str | None = None,
    repair_hint: str | None = None,
    job_description_id: str | None = None,
    evaluation_id: str | None = None,
    result_preview: dict[str, Any] | None = None,
) -> None:
    """合并写入 HR 任务状态。"""
    settings = get_settings()
    ttl = settings.hr_task_ttl_seconds
    key = f"{HR_TASK_KEY_PREFIX}{task_id}"
    existing = await redis_get_json(key) or {}
    payload: dict[str, Any] = {
        **existing,
        "task_id": task_id,
        "status": status,
        "message": message,
    }
    if tenant_id is not None:
        payload["tenant_id"] = tenant_id
    if progress is not None:
        payload["progress"] = progress
    if error_code is not None:
        payload["error_code"] = error_code
    if repair_hint is not None:
        payload["repair_hint"] = repair_hint
    if job_description_id is not None:
        payload["job_description_id"] = job_description_id
    if evaluation_id is not None:
        payload["evaluation_id"] = evaluation_id
    if result_preview is not None:
        payload["result_preview"] = result_preview
    await redis_set_json(key, payload, ttl_seconds=ttl)


def hr_task_init_redis(
    task_id: str,
    tenant_id: str,
    *,
    kind: str,
) -> dict[str, Any]:
    """构造首次写入 Redis 的 payload（由路由层 redis_set_json 调用）。"""
    return {
        "task_id": task_id,
        "tenant_id": tenant_id,
        "task_kind": kind,
        "status": "pending",
        "message": "任务已创建，正在排队",
        "progress": 0,
    }


def new_hr_task_id() -> str:
    return str(uuid.uuid4())
