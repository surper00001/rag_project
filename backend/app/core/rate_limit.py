"""基于 Redis 的限流，按 user_id 或 IP 区分。"""
from app.config import get_settings
from app.core.redis_client import redis_incr


async def check_rate_limit_chat(identifier: str) -> tuple[bool, int]:
    """
    检查当前用户/IP 是否超过对话限流。
    返回 (是否允许, 当前已用次数)。
    identifier 为已登录用户的 user_id 或 IP。
    """
    settings = get_settings()
    key = f"rl:chat:{identifier}"
    ttl = 60  # 1 分钟窗口
    n = await redis_incr(key, ttl_seconds=ttl)
    limit = settings.rate_limit_chat_per_minute
    return n <= limit, n


async def check_rate_limit_auth(identifier: str) -> tuple[bool, int]:
    """
    检查认证接口限流（登录/注册/验证码登录）。
    返回 (是否允许, 当前已用次数)。
    """
    settings = get_settings()
    key = f"rl:auth:{identifier}"
    ttl = 60
    n = await redis_incr(key, ttl_seconds=ttl)
    limit = settings.rate_limit_auth_per_minute
    return n <= limit, n


async def check_rate_limit_email_code_send(identifier: str) -> tuple[bool, int]:
    """
    检查邮箱验证码发送接口限流。
    返回 (是否允许, 当前已用次数)。
    """
    settings = get_settings()
    key = f"rl:email_code_send:{identifier}"
    ttl = 60
    n = await redis_incr(key, ttl_seconds=ttl)
    limit = settings.rate_limit_email_code_send_per_minute
    return n <= limit, n
