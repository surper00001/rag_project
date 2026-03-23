"""Cloudflare Turnstile 人机验证；未配置 secret 时跳过校验。"""
import httpx
from app.config import get_settings

# Cloudflare Turnstile 官方 dummy keys（用于本地联调/测试）
# - Sitekey:  1x00000000000000000000AA（前端用，永远通过）
# - Secret:   1x0000000000000000000000000000000AA（后端用，永远 success）
TURNSTILE_DUMMY_SECRET_ALWAYS_PASS = "1x0000000000000000000000000000000AA"


async def verify_turnstile(token: str) -> bool:
    """校验前端传来的 Turnstile token；未配置密钥时直接返回 True。"""
    settings = get_settings()
    if not settings.turnstile_secret_key:
        return True
    # 本地联调用：官方 dummy secret 下直接放行（允许 token 为空，避免必须创建 widget 才能跑通流程）
    if settings.turnstile_secret_key == TURNSTILE_DUMMY_SECRET_ALWAYS_PASS:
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
