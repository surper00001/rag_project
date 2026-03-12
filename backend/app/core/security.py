"""密码哈希、JWT（access token）、不透明 refresh token（存 Redis）。"""
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from passlib.context import CryptContext
from app.config import get_settings
from app.core.redis_client import redis_get, redis_set, redis_delete

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """对密码做 bcrypt 哈希。"""
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """校验明文密码与哈希是否一致。"""
    return pwd_context.verify(plain, hashed)


def create_access_token(user_id: str) -> str:
    """生成 JWT access token，过期时间由配置决定。"""
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": user_id, "exp": expire, "type": "access"}
    return jwt.encode(
        payload,
        settings.jwt_secret,
        algorithm="HS256",
    )


def decode_access_token(token: str) -> dict[str, Any] | None:
    """解析并校验 JWT access token，无效或非 access 类型返回 None。"""
    try:
        payload = jwt.decode(
            token,
            get_settings().jwt_secret,
            algorithms=["HS256"],
        )
        if payload.get("type") != "access":
            return None
        return payload
    except jwt.PyJWTError:
        return None


REFRESH_PREFIX = "refresh:"  # Redis 中 refresh token 的 key 前缀


def create_refresh_token(user_id: str) -> str:
    """生成不透明的 refresh token（随机串，与 user_id 无直接编码关系）。"""
    token = secrets.token_hex(32)
    return token


async def store_refresh_token(token: str, user_id: str) -> bool:
    """将 refresh token 与 user_id 存入 Redis，并设置 TTL。"""
    settings = get_settings()
    ttl = settings.refresh_token_expire_days * 24 * 3600
    key = REFRESH_PREFIX + token
    return await redis_set(key, user_id, ttl_seconds=ttl)


async def get_user_id_by_refresh_token(token: str) -> str | None:
    """根据 refresh token 从 Redis 取出 user_id，不存在或过期返回 None。"""
    key = REFRESH_PREFIX + token
    return await redis_get(key)


async def revoke_refresh_token(token: str) -> bool:
    """使 refresh token 失效（从 Redis 删除）。"""
    key = REFRESH_PREFIX + token
    return await redis_delete(key)
