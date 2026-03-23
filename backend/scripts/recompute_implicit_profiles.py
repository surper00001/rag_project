"""
周更隐式画像：为所有用户重算 implicit_profile_json（基于最近 7 天 UserLog）。
用法（在 backend 目录、已激活 venv 且配置好 DB）：
  python -m scripts.recompute_implicit_profiles
可配合 cron 每周执行一次。
"""
import asyncio
import sys
from pathlib import Path

# 保证 backend 根在 path 中
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select
from app.core.db.session import async_session_maker
from app.models.user import User
from app.services.implicit_profile import recompute_implicit_profile


async def main() -> None:
    async with async_session_maker() as session:
        r = await session.execute(select(User.id))
        user_ids = [row[0] for row in r.fetchall()]
    for uid in user_ids:
        async with async_session_maker() as session:
            try:
                await recompute_implicit_profile(session, uid)
                await session.commit()
                print(f"OK user_id={uid}")
            except Exception as e:
                await session.rollback()
                print(f"FAIL user_id={uid} err={e}", file=sys.stderr)
    print("Done.")


if __name__ == "__main__":
    asyncio.run(main())
