"""租户 + HR 表及 knowledge_bases.tenant_id（执行 manual SQL 脚本）

Revision ID: 001_tenant_hr
Revises:
Create Date: 2026-03-24

内容来自 migrations/manual/001_tenant_hr.sql，与 ORM 一致。
downgrade 未实现（生产环境请勿随意回滚 DDL）。
"""
from __future__ import annotations

from pathlib import Path

import psycopg

# revision identifiers, used by Alembic.
revision = "001_tenant_hr"
down_revision = None
branch_labels = None
depends_on = None


def _backend_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _dsn() -> str:
    """与业务 .env 相同；psycopg 使用 postgresql:// 形式。"""
    from app.config import get_settings

    url = get_settings().database_url
    if url.startswith("postgresql+asyncpg://"):
        return url.replace("postgresql+asyncpg://", "postgresql://", 1)
    if url.startswith("postgresql+psycopg://"):
        return url.replace("postgresql+psycopg://", "postgresql://", 1)
    return url


def upgrade() -> None:
    sql_path = _backend_root() / "migrations" / "manual" / "001_tenant_hr.sql"
    body = sql_path.read_text(encoding="utf-8")
    # 独立连接 + autocommit：避免与 Alembic 事务嵌套，且支持多语句 / DO 块
    with psycopg.connect(_dsn(), autocommit=True) as conn:
        conn.execute(body)


def downgrade() -> None:
    raise NotImplementedError("请使用备份恢复；本迁移不回删租户/HR 表")
