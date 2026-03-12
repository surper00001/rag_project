"""Redis 异步客户端，用于 refresh token 存储与限流、入库任务状态与分片上传元数据。"""
import json
from typing import Any

from redis.asyncio import Redis, from_url
from app.config import get_settings

_redis: Redis | None = None


async def get_redis() -> Redis | None:
    """获取全局 Redis 连接；连接失败时返回 None。"""
    global _redis
    if _redis is None:
        url = get_settings().redis_url
        try:
            _redis = from_url(url, decode_responses=True)
            await _redis.ping()
        except Exception:
            _redis = None
    return _redis


async def redis_set(key: str, value: str, ttl_seconds: int | None = None) -> bool:
    """设置 key-value，可选 TTL（秒）；Redis 不可用时返回 False。"""
    r = await get_redis()
    if r is None:
        return False
    try:
        if ttl_seconds:
            await r.setex(key, ttl_seconds, value)
        else:
            await r.set(key, value)
        return True
    except Exception:
        return False


async def redis_get(key: str) -> str | None:
    """根据 key 取值；不存在或 Redis 不可用时返回 None。"""
    r = await get_redis()
    if r is None:
        return None
    try:
        return await r.get(key)
    except Exception:
        return None


async def redis_delete(key: str) -> bool:
    """删除 key；Redis 不可用时返回 False。"""
    r = await get_redis()
    if r is None:
        return False
    try:
        await r.delete(key)
        return True
    except Exception:
        return False


async def redis_incr(key: str, ttl_seconds: int | None = None) -> int:
    """将 key 自增 1；若提供 ttl_seconds 且为首次自增则设置过期；失败返回 0。"""
    r = await get_redis()
    if r is None:
        return 0
    try:
        n = await r.incr(key)
        if ttl_seconds and n == 1:
            await r.expire(key, ttl_seconds)
        return n
    except Exception:
        return 0


async def redis_set_json(key: str, value: dict[str, Any], ttl_seconds: int | None = None) -> bool:
    """将 dict 序列化为 JSON 后写入；Redis 不可用时返回 False。"""
    try:
        raw = json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError):
        return False
    return await redis_set(key, raw, ttl_seconds=ttl_seconds)


async def redis_get_json(key: str) -> dict[str, Any] | None:
    """根据 key 读取 JSON 并反序列化为 dict；不存在或 Redis 不可用时返回 None。"""
    raw = await redis_get(key)
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return None
