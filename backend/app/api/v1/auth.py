"""认证 API：登录、注册、刷新令牌、登出。双 token + 可选人机验证。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.config import get_settings
from app.core.captcha import verify_turnstile
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    store_refresh_token,
    get_user_id_by_refresh_token,
    revoke_refresh_token,
)
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    RefreshRequest,
    LogoutRequest,
)

router = APIRouter()


@router.post("/auth/login", response_model=TokenResponse, summary="登录", description="用户名密码登录，返回 access_token 与 refresh_token；若配置了 Turnstile 则需传 captcha_token。")
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    if get_settings().turnstile_secret_key and not await verify_turnstile(body.captcha_token):
        raise HTTPException(status_code=400, detail="Captcha verification failed")
    result = await db.execute(select(User).where(User.username == body.username, User.is_active.is_(True)))
    user = result.scalar_one_or_none()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    access = create_access_token(user.id)
    refresh = create_refresh_token(user.id)
    await store_refresh_token(refresh, user.id)
    expires_in = get_settings().access_token_expire_minutes * 60
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=expires_in,
    )


@router.post("/auth/register", response_model=TokenResponse, summary="注册", description="注册新用户，成功后返回 token；若配置了 Turnstile 则需传 captcha_token。")
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    if get_settings().turnstile_secret_key and not await verify_turnstile(body.captcha_token):
        raise HTTPException(status_code=400, detail="Captcha verification failed")
    result = await db.execute(select(User).where(User.username == body.username))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Username already exists")
    if body.email:
        r2 = await db.execute(select(User).where(User.email == body.email))
        if r2.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Email already exists")
    user = User(
        username=body.username,
        email=body.email,
        password_hash=hash_password(body.password),
    )
    db.add(user)
    await db.flush()
    access = create_access_token(user.id)
    refresh = create_refresh_token(user.id)
    await store_refresh_token(refresh, user.id)
    expires_in = get_settings().access_token_expire_minutes * 60
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=expires_in,
    )


@router.post("/auth/refresh", response_model=TokenResponse, summary="刷新令牌", description="用 refresh_token 换取新的 access_token 与 refresh_token；旧 refresh_token 将失效。")
async def refresh(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    user_id = await get_user_id_by_refresh_token(body.refresh_token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    result = await db.execute(select(User).where(User.id == user_id, User.is_active.is_(True)))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    await revoke_refresh_token(body.refresh_token)
    access = create_access_token(user.id)
    new_refresh = create_refresh_token(user.id)
    await store_refresh_token(new_refresh, user.id)
    expires_in = get_settings().access_token_expire_minutes * 60
    return TokenResponse(
        access_token=access,
        refresh_token=new_refresh,
        expires_in=expires_in,
    )


@router.post("/auth/logout", summary="登出", description="提交 refresh_token 使该令牌失效；可选，不传则仅客户端清除本地 token。")
async def logout(body: LogoutRequest):
    if body.refresh_token:
        await revoke_refresh_token(body.refresh_token)
    return {"ok": True}
