"""认证 API：登录、注册、刷新令牌、登出。双 token + 可选人机验证。"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.config import get_settings
from app.core.captcha import verify_turnstile
from app.core.rate_limit import check_rate_limit_auth, check_rate_limit_email_code_send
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
    SendEmailCodeRequest,
    EmailCodeLoginRequest,
    TokenResponse,
    RefreshRequest,
    LogoutRequest,
)
from app.services.audit_log import write_user_log
from app.services.email_code_service import send_email_code, verify_email_code

router = APIRouter()


def _client_identifier(request: Request, extra: str = "") -> str:
    client_host = request.client.host if request.client else "unknown"
    return f"{client_host}:{extra}" if extra else client_host


@router.post("/auth/email-code/send", summary="发送邮箱验证码", description="发送邮箱验证码（用于注册/邮箱登录）。")
async def send_auth_email_code(body: SendEmailCodeRequest, request: Request, db: AsyncSession = Depends(get_db)):
    if get_settings().turnstile_secret_key and not await verify_turnstile(body.captcha_token):
        raise HTTPException(status_code=400, detail="Captcha verification failed")

    allowed, _ = await check_rate_limit_email_code_send(_client_identifier(request, body.email))
    if not allowed:
        raise HTTPException(status_code=429, detail="Too many requests")

    try:
        await send_email_code(body.email, body.scene)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to send email code")

    await write_user_log(
        db,
        user_id=None,
        action="auth.email_code_send",
        request=request,
        status_code=200,
        meta={"email": body.email, "scene": body.scene},
    )
    return {"ok": True}


@router.post("/auth/login", response_model=TokenResponse, summary="登录", description="用户名密码登录，返回 access_token 与 refresh_token；若配置了 Turnstile 则需传 captcha_token。")
async def login(body: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    if get_settings().turnstile_secret_key and not await verify_turnstile(body.captcha_token):
        await write_user_log(
            db,
            user_id=None,
            action="auth.login_failed",
            request=request,
            status_code=400,
            meta={"reason": "captcha_failed", "username": body.username},
        )
        raise HTTPException(status_code=400, detail="Captcha verification failed")
    allowed, _ = await check_rate_limit_auth(_client_identifier(request, body.username))
    if not allowed:
        raise HTTPException(status_code=429, detail="Too many requests")
    result = await db.execute(select(User).where(User.username == body.username, User.is_active.is_(True)))
    user = result.scalar_one_or_none()
    if not user or not verify_password(body.password, user.password_hash):
        await write_user_log(
            db,
            user_id=user.id if user else None,
            action="auth.login_failed",
            request=request,
            status_code=401,
            meta={"reason": "invalid_credentials", "username": body.username},
        )
        raise HTTPException(status_code=401, detail="Invalid username or password")
    access = create_access_token(user.id)
    refresh = create_refresh_token(user.id)
    await store_refresh_token(refresh, user.id)
    expires_in = get_settings().access_token_expire_minutes * 60
    await write_user_log(
        db,
        user_id=user.id,
        action="auth.login",
        request=request,
        status_code=200,
        meta={"username": user.username},
    )
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=expires_in,
    )


@router.post("/auth/login/email-code", response_model=TokenResponse, summary="邮箱验证码登录", description="邮箱+验证码登录，返回 access_token 与 refresh_token。")
async def login_by_email_code(body: EmailCodeLoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    if get_settings().turnstile_secret_key and not await verify_turnstile(body.captcha_token):
        raise HTTPException(status_code=400, detail="Captcha verification failed")

    allowed, _ = await check_rate_limit_auth(_client_identifier(request, body.email))
    if not allowed:
        raise HTTPException(status_code=429, detail="Too many requests")

    is_valid = await verify_email_code(body.email, "login", body.code)
    if not is_valid:
        await write_user_log(
            db,
            user_id=None,
            action="auth.email_login_failed",
            request=request,
            status_code=401,
            meta={"reason": "invalid_email_code", "email": body.email},
        )
        raise HTTPException(status_code=401, detail="Invalid or expired email code")

    result = await db.execute(select(User).where(User.email == body.email, User.is_active.is_(True)))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User with email not found")

    access = create_access_token(user.id)
    refresh = create_refresh_token(user.id)
    await store_refresh_token(refresh, user.id)
    expires_in = get_settings().access_token_expire_minutes * 60
    await write_user_log(
        db,
        user_id=user.id,
        action="auth.email_login",
        request=request,
        status_code=200,
        meta={"username": user.username, "email": user.email},
    )
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=expires_in,
    )


@router.post("/auth/register", response_model=TokenResponse, summary="注册", description="注册新用户，成功后返回 token；若配置了 Turnstile 则需传 captcha_token。")
async def register(body: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    if get_settings().turnstile_secret_key and not await verify_turnstile(body.captcha_token):
        await write_user_log(
            db,
            user_id=None,
            action="auth.register_failed",
            request=request,
            status_code=400,
            meta={"reason": "captcha_failed", "username": body.username, "email": body.email},
        )
        raise HTTPException(status_code=400, detail="Captcha verification failed")
    allowed, _ = await check_rate_limit_auth(_client_identifier(request, body.username))
    if not allowed:
        raise HTTPException(status_code=429, detail="Too many requests")

    email_code_valid = await verify_email_code(body.email, "register", body.email_code)
    if not email_code_valid:
        raise HTTPException(status_code=400, detail="Invalid or expired email code")

    result = await db.execute(select(User).where(User.username == body.username))
    if result.scalar_one_or_none():
        await write_user_log(
            db,
            user_id=None,
            action="auth.register_failed",
            request=request,
            status_code=400,
            meta={"reason": "username_exists", "username": body.username},
        )
        raise HTTPException(status_code=400, detail="Username already exists")
    r2 = await db.execute(select(User).where(User.email == body.email))
    if r2.scalar_one_or_none():
        await write_user_log(
            db,
            user_id=None,
            action="auth.register_failed",
            request=request,
            status_code=400,
            meta={"reason": "email_exists", "email": body.email},
        )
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
    await write_user_log(
        db,
        user_id=user.id,
        action="auth.register",
        request=request,
        status_code=200,
        meta={"username": user.username, "email": user.email},
    )
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=expires_in,
    )


@router.post("/auth/refresh", response_model=TokenResponse, summary="刷新令牌", description="用 refresh_token 换取新的 access_token 与 refresh_token；旧 refresh_token 将失效。")
async def refresh(body: RefreshRequest, request: Request, db: AsyncSession = Depends(get_db)):
    user_id = await get_user_id_by_refresh_token(body.refresh_token)
    if not user_id:
        await write_user_log(
            db,
            user_id=None,
            action="auth.refresh_failed",
            request=request,
            status_code=401,
            meta={"reason": "invalid_refresh_token"},
        )
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    result = await db.execute(select(User).where(User.id == user_id, User.is_active.is_(True)))
    user = result.scalar_one_or_none()
    if not user:
        await write_user_log(
            db,
            user_id=user_id,
            action="auth.refresh_failed",
            request=request,
            status_code=401,
            meta={"reason": "user_not_found_or_inactive"},
        )
        raise HTTPException(status_code=401, detail="User not found or inactive")
    await revoke_refresh_token(body.refresh_token)
    access = create_access_token(user.id)
    new_refresh = create_refresh_token(user.id)
    await store_refresh_token(new_refresh, user.id)
    expires_in = get_settings().access_token_expire_minutes * 60
    await write_user_log(
        db,
        user_id=user.id,
        action="auth.refresh",
        request=request,
        status_code=200,
    )
    return TokenResponse(
        access_token=access,
        refresh_token=new_refresh,
        expires_in=expires_in,
    )


@router.post("/auth/logout", summary="登出", description="提交 refresh_token 使该令牌失效；可选，不传则仅客户端清除本地 token。")
async def logout(body: LogoutRequest, request: Request, db: AsyncSession = Depends(get_db)):
    if body.refresh_token:
        await revoke_refresh_token(body.refresh_token)
    await write_user_log(
        db,
        user_id=None,
        action="auth.logout",
        request=request,
        status_code=200,
    )
    return {"ok": True}
