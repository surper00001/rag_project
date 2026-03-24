"""邮箱验证码服务：发送、校验、销毁。"""
from __future__ import annotations

import random
from datetime import datetime, timezone

from app.config import get_settings
from app.core.redis_client import redis_delete, redis_get, redis_incr, redis_set
from app.services.email.providers.base import EmailMessage
from app.services.email.providers.factory import get_email_provider


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _scene_key(scene: str) -> str:
    return scene.strip().lower()


def _code_key(scene: str, email: str) -> str:
    return f"auth:email_code:{_scene_key(scene)}:{_normalize_email(email)}"


def _cooldown_key(scene: str, email: str) -> str:
    return f"auth:email_cooldown:{_scene_key(scene)}:{_normalize_email(email)}"


def _daily_key(scene: str, email: str) -> str:
    date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    return f"auth:email_daily:{_scene_key(scene)}:{date_str}:{_normalize_email(email)}"


def _generate_code() -> str:
    return f"{random.randint(0, 999999):06d}"


async def send_email_code(email: str, scene: str) -> None:
    settings = get_settings()
    normalized_email = _normalize_email(email)

    cooldown_exists = await redis_get(_cooldown_key(scene, normalized_email))
    if cooldown_exists is not None:
        raise ValueError("Code sent too frequently, please try later")

    daily_count = await redis_incr(_daily_key(scene, normalized_email), ttl_seconds=86400)
    if daily_count > settings.email_code_daily_limit:
        raise ValueError("Daily email code limit exceeded")

    code = _generate_code()
    ok = await redis_set(_code_key(scene, normalized_email), code, ttl_seconds=settings.email_code_ttl_seconds)
    if not ok:
        raise RuntimeError("Failed to store email code")
    await redis_set(_cooldown_key(scene, normalized_email), "1", ttl_seconds=settings.email_code_resend_seconds)

    provider = get_email_provider()
    ttl_minutes = max(1, settings.email_code_ttl_seconds // 60)
    try:
        await provider.send(
            EmailMessage(
                to_email=normalized_email,
                subject="邮箱验证码",
                text_body=f"您的验证码是：{code}，{ttl_minutes} 分钟内有效。若非本人操作请忽略此邮件。",
            )
        )
    except Exception:
        await redis_delete(_code_key(scene, normalized_email))
        await redis_delete(_cooldown_key(scene, normalized_email))
        raise


async def verify_email_code(email: str, scene: str, code: str) -> bool:
    normalized_email = _normalize_email(email)
    stored = await redis_get(_code_key(scene, normalized_email))
    if stored is None:
        return False
    if stored != code.strip():
        return False
    await redis_delete(_code_key(scene, normalized_email))
    await redis_delete(_cooldown_key(scene, normalized_email))
    return True

