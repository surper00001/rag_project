-- 管理员 & 用户审计日志：数据库改表脚本（PostgreSQL）
-- 用法示例：
--   psql "postgresql://postgres:postgres@localhost:5432/ai_project" -f backend/scripts/20260318_admin_user_logs.sql
--
-- 说明：
-- - 本项目当前未使用 Alembic，启动时仅 create_all，不会自动 alter 旧表；
--   所以需要用 SQL 显式修改已有表结构。
-- - 本脚本可重复执行（使用 IF NOT EXISTS / 条件判断）。

BEGIN;

-- 1) users 表：新增 is_admin（管理员标记）
ALTER TABLE IF EXISTS users
  ADD COLUMN IF NOT EXISTS is_admin BOOLEAN NOT NULL DEFAULT FALSE;

-- 2) user_logs 表：审计日志（认证 + 对话 + 知识库 + RAG）
CREATE TABLE IF NOT EXISTS user_logs (
  id VARCHAR(36) PRIMARY KEY,
  user_id VARCHAR(36) NULL,
  action VARCHAR(64) NOT NULL,
  path VARCHAR(256) NOT NULL,
  method VARCHAR(16) NOT NULL,
  status_code INT NULL,
  ip VARCHAR(64) NULL,
  user_agent VARCHAR(256) NULL,
  meta JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3) 索引（常用查询：时间/用户/动作）
CREATE INDEX IF NOT EXISTS ix_user_logs_created_at ON user_logs (created_at DESC);
CREATE INDEX IF NOT EXISTS ix_user_logs_user_id_created_at ON user_logs (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_user_logs_action_created_at ON user_logs (action, created_at DESC);

COMMIT;

