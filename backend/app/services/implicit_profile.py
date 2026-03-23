"""
隐式画像更新：基于 UserLog 等行为数据聚合，写入 user_profiles.implicit_profile_json。
供「定期更新」与「触发式重算」使用；后续可扩展为写入 user_tag_edges (source=implicit)。
"""
from datetime import datetime, timezone, timedelta
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_log import UserLog
from app.models.user_profile import UserProfile


async def recompute_implicit_profile(db: AsyncSession, user_id: str) -> dict:
    """
    根据最近 7 天 UserLog 聚合该用户的隐式画像并写回 user_profiles.implicit_profile_json。
    返回更新后的 implicit_profile_json（便于调用方返回或落库）。
    """
    since = datetime.now(timezone.utc) - timedelta(days=7)
    r = await db.execute(
        select(UserLog.action, func.count(UserLog.id).label("cnt"))
        .where(UserLog.user_id == user_id, UserLog.created_at >= since)
        .group_by(UserLog.action)
    )
    rows = r.all()
    activity_7d = {row[0]: row[1] for row in rows}

    implicit = {
        "activity_7d": activity_7d,
        "last_recomputed_at": datetime.now(timezone.utc).isoformat(),
    }

    r2 = await db.execute(select(UserProfile).where(UserProfile.user_id == user_id))
    profile = r2.scalar_one_or_none()
    if not profile:
        profile = UserProfile(
            user_id=user_id,
            explicit_profile_json={},
            implicit_profile_json=implicit,
        )
        db.add(profile)
    else:
        profile.implicit_profile_json = implicit

    await db.flush()
    return implicit
