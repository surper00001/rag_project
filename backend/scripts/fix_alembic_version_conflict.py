"""若 alembic upgrade 报 alembic_version 与 pg_type 冲突，执行一次后重试 upgrade。"""
from pathlib import Path

from dotenv import load_dotenv
import psycopg

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
from app.config import get_settings  # noqa: E402

u = get_settings().database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
with psycopg.connect(u, autocommit=True) as conn:
    conn.execute("DROP TABLE IF EXISTS alembic_version CASCADE")
    conn.execute("DROP TYPE IF EXISTS alembic_version CASCADE")
print("ok: alembic_version 已清理，可再执行 uv run alembic upgrade head")
