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
