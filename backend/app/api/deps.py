"""通用依赖：get_db、get_current_user、当前租户上下文（X-Tenant-Id）等。"""
from collections.abc import AsyncGenerator
from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.session import async_session_maker
from app.core.hr_errors import TENANT_FORBIDDEN
from app.core.security import decode_access_token
from app.models.tenant import UserTenant
from app.models.user import User


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """注入异步数据库会话；请求结束时自动 commit/rollback/close。"""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def _get_user_from_token(
    authorization: str | None,
    db: AsyncSession,
) -> User | None:
    """从请求头 Authorization 中解析 JWT，查询并返回当前用户；无效或未登录返回 None。"""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization[7:].strip()
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        return None
    user_id = payload["sub"]
    result = await db.execute(select(User).where(User.id == user_id, User.is_active.is_(True)))
    return result.scalar_one_or_none()


async def get_current_user(
    authorization: str | None = Header(None),
    db: AsyncSession = Depends(get_db),
) -> User:
    """依赖：必须已登录，否则 401。"""
    user = await _get_user_from_token(authorization, db)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


async def get_current_admin(
    authorization: str | None = Header(None),
    db: AsyncSession = Depends(get_db),
) -> User:
    """依赖：必须是管理员，否则 403。"""
    user = await get_current_user(authorization=authorization, db=db)
    if not getattr(user, "is_admin", False):
        raise HTTPException(status_code=403, detail="Admin required")
    return user


async def get_current_user_optional(
    authorization: str | None = Header(None),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """依赖：已登录则返回用户，未登录返回 None。"""
    return await _get_user_from_token(authorization, db)


@dataclass(frozen=True)
class TenantUserContext:
    """当前请求解析得到的用户与租户：须同时满足 JWT 有效且 user_tenants 存在成员关系。"""

    user: User
    tenant_id: str


async def get_tenant_context(
    authorization: str | None = Header(None),
    x_tenant_id: str | None = Header(None, alias="X-Tenant-Id"),
    db: AsyncSession = Depends(get_db),
) -> TenantUserContext:
    """
    HR / 租户级知识库接口依赖：必须登录，且请求头携带 X-Tenant-Id；
    校验用户是否属于该租户（docs/01 multi-hr）。
    """
    user = await _get_user_from_token(authorization, db)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if not x_tenant_id or not str(x_tenant_id).strip():
        raise HTTPException(status_code=400, detail="缺少请求头 X-Tenant-Id")
    tid = str(x_tenant_id).strip()
    r = await db.execute(
        select(UserTenant).where(
            UserTenant.user_id == user.id,
            UserTenant.tenant_id == tid,
        )
    )
    if r.scalar_one_or_none() is None:
        raise HTTPException(status_code=403, detail=TENANT_FORBIDDEN)
    return TenantUserContext(user=user, tenant_id=tid)
