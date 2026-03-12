"""Cloudflare Turnstile 人机验证；未配置 secret 时跳过校验。"""
import httpx
from app.config import get_settings


async def verify_turnstile(token: str) -> bool:
    """校验前端传来的 Turnstile token；未配置密钥时直接返回 True。"""
    settings = get_settings()
    if not settings.turnstile_secret_key:
        return True
    if not token:
        return False
    try:
        async with httpx.AsyncClient() as client:
            r = await client.post(
                "https://challenges.cloudflare.com/turnstile/v0/siteverify",
                data={
                    "secret": settings.turnstile_secret_key,
                    "response": token,
                },
                timeout=10.0,
            )
            data = r.json()
            return data.get("success") is True
    except Exception:
        return False
