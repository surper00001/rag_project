"""审计日志服务：写入 user_logs（失败不影响主流程）。"""
from __future__ import annotations

import uuid

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_log import UserLog
from app.utils.logging import get_logger

log = get_logger("audit_log")


async def write_user_log(
    db: AsyncSession,
    *,
    user_id: str | None,
    action: str,
    request: Request,
    status_code: int | None = None,
    meta: dict | None = None,
) -> None:
    """写入一条审计日志。异常会被吞掉，避免影响业务请求。"""
    try:
        ua = request.headers.get("User-Agent")
        ip = (request.client.host if request.client else None) or request.headers.get("X-Forwarded-For")
        item = UserLog(
            id=str(uuid.uuid4()),
            user_id=user_id,
            action=action,
            path=str(request.url.path),
            method=str(request.method),
            status_code=status_code,
            ip=ip,
            user_agent=ua,
            meta=meta or {},
        )
        db.add(item)
        await db.flush()
    except Exception as e:
        log.warning("写入审计日志失败（已降级）", error=str(e), action=action)

