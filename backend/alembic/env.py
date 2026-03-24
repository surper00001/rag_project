"""
Alembic 运行环境：使用同步 PostgreSQL URL（psycopg3），与 asyncpg 业务库同源。

加载 backend/.env 后读取 DATABASE_URL，将 postgresql+asyncpg:// 转为 postgresql://
供 psycopg 使用。target_metadata 须包含全部 ORM 模型以便后续 autogenerate。
"""
from __future__ import annotations

import os
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import engine_from_config, pool

# backend 根目录（alembic 的上一级）
_BACKEND_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(_BACKEND_ROOT / ".env")

from app.core.db.base import Base  # noqa: E402
from app.core.vector.pgvector_store import EmbeddingVector  # noqa: E402, F401
from app.models import (  # noqa: E402
    Conversation,
    DocumentChunk,
    HrCandidate,
    HrCandidateStatusHistory,
    HrEvaluation,
    HrJobDescription,
    HrResume,
    HrRubric,
    KnowledgeBase,
    KnowledgeDocument,
    Message,
    Tenant,
    User,
    UserLog,
    UserProfile,
    UserTag,
    UserTagEdge,
    UserTenant,
)

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# 避免 “import 未使用” 优化掉侧效应：注册 metadata
_ = (
    Conversation,
    Message,
    KnowledgeBase,
    KnowledgeDocument,
    DocumentChunk,
    User,
    UserLog,
    UserProfile,
    UserTag,
    UserTagEdge,
    Tenant,
    UserTenant,
    HrJobDescription,
    HrRubric,
    HrCandidate,
    HrResume,
    HrEvaluation,
    HrCandidateStatusHistory,
    EmbeddingVector,
)


def get_sync_database_url() -> str:
    """与 Settings.database_url 一致，转为同步驱动 URL。"""
    url = (os.environ.get("DATABASE_URL") or "").strip()
    if not url:
        from app.config import get_settings

        url = get_settings().database_url
    if url.startswith("postgresql+asyncpg://"):
        return url.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def run_migrations_offline() -> None:
    url = get_sync_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    configuration = config.get_section(config.config_ini_section) or {}
    configuration["sqlalchemy.url"] = get_sync_database_url()
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
