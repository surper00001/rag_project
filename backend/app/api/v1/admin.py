"""管理员 API：用户管理、用户审计日志查询。"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_admin
from app.models.user import User

router = APIRouter()


class PatchUserRequest(BaseModel):
    """管理员修改用户：启用/禁用、设置/取消管理员。"""

    is_active: bool | None = Field(None, description="是否启用")
    is_admin: bool | None = Field(None, description="是否管理员")


@router.get(
    "/admin/users",
    summary="用户列表（管理员）",
    description="分页列出用户，可按 username/email 模糊搜索。",
)
async def admin_list_users(
    q: str = Query("", description="搜索关键字（username/email）"),
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(20, ge=1, le=200, description="每页条数"),
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_admin),
):
    stmt = select(User)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(User.username.ilike(like), User.email.ilike(like)))
    stmt = stmt.order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    r = await db.execute(stmt)
    users = r.scalars().all()

    count_stmt = select(func.count()).select_from(User)
    if q:
        like = f"%{q}%"
        count_stmt = count_stmt.where(or_(User.username.ilike(like), User.email.ilike(like)))
    total = (await db.execute(count_stmt)).scalar_one()

    return {
        "page": page,
        "page_size": page_size,
        "total": int(total),
        "items": [
            {
                "id": u.id,
                "username": u.username,
                "email": u.email,
                "is_active": u.is_active,
                "is_admin": getattr(u, "is_admin", False),
                "created_at": u.created_at.isoformat() if u.created_at else None,
                "updated_at": u.updated_at.isoformat() if u.updated_at else None,
            }
            for u in users
        ],
    }


@router.patch(
    "/admin/users/{user_id}",
    summary="修改用户（管理员）",
    description="仅允许修改 is_active / is_admin；不修改密码与其他字段。",
)
async def admin_patch_user(
    user_id: str,
    body: PatchUserRequest,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    if admin.id == user_id and body.is_admin is False:
        raise HTTPException(status_code=400, detail="不能取消自己的管理员权限")

    r = await db.execute(select(User).where(User.id == user_id))
    user = r.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    if body.is_active is not None:
        user.is_active = body.is_active
    if body.is_admin is not None:
        user.is_admin = body.is_admin

    await db.flush()
    await db.refresh(user)
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "is_active": user.is_active,
        "is_admin": user.is_admin,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "updated_at": user.updated_at.isoformat() if user.updated_at else None,
    }


class UserLogItem(BaseModel):
    id: str
    user_id: str | None
    action: str
    path: str
    method: str
    status_code: int | None
    ip: str | None
    user_agent: str | None
    meta: dict
    created_at: datetime


@router.get(
    "/admin/user-logs",
    summary="用户审计日志（管理员）",
    description="按 user_id/action/时间范围过滤，分页返回。",
)
async def admin_list_user_logs(
    user_id: str | None = Query(None, description="筛选指定用户"),
    action: str | None = Query(None, description="筛选动作（前缀匹配，如 auth.）"),
    start_at: datetime | None = Query(None, description="开始时间（ISO 8601）"),
    end_at: datetime | None = Query(None, description="结束时间（ISO 8601）"),
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(50, ge=1, le=200, description="每页条数"),
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_admin),
):
    # 延迟导入，避免循环依赖（models/__init__ 会导入很多）
    from app.models.user_log import UserLog

    stmt = select(UserLog)
    if user_id:
        stmt = stmt.where(UserLog.user_id == user_id)
    if action:
        stmt = stmt.where(UserLog.action.ilike(f"{action}%"))
    if start_at:
        stmt = stmt.where(UserLog.created_at >= start_at)
    if end_at:
        stmt = stmt.where(UserLog.created_at <= end_at)

    stmt = stmt.order_by(UserLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    r = await db.execute(stmt)
    logs = r.scalars().all()

    count_stmt = select(func.count()).select_from(UserLog)
    if user_id:
        count_stmt = count_stmt.where(UserLog.user_id == user_id)
    if action:
        count_stmt = count_stmt.where(UserLog.action.ilike(f"{action}%"))
    if start_at:
        count_stmt = count_stmt.where(UserLog.created_at >= start_at)
    if end_at:
        count_stmt = count_stmt.where(UserLog.created_at <= end_at)
    total = (await db.execute(count_stmt)).scalar_one()

    return {
        "page": page,
        "page_size": page_size,
        "total": int(total),
        "items": [
            {
                "id": x.id,
                "user_id": x.user_id,
                "action": x.action,
                "path": x.path,
                "method": x.method,
                "status_code": x.status_code,
                "ip": x.ip,
                "user_agent": x.user_agent,
                "meta": x.meta or {},
                "created_at": x.created_at,
            }
            for x in logs
        ],
    }

