-- 用户画像与标签表（PostgreSQL）
-- 用法：psql "<connection_string>" -f backend/scripts/20260319_user_profiles_tags.sql
-- 若使用 init_db 的 create_all，则无需单独执行本脚本。

BEGIN;

-- 1) user_profiles：每个用户一条，显式/隐式画像 JSON
CREATE TABLE IF NOT EXISTS user_profiles (
  user_id VARCHAR(36) PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  explicit_profile_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  implicit_profile_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2) user_tags：标签字典（内置选项）
CREATE TABLE IF NOT EXISTS user_tags (
  id VARCHAR(36) PRIMARY KEY,
  key VARCHAR(64) NOT NULL UNIQUE,
  category VARCHAR(32) NOT NULL,
  label_zh VARCHAR(128) NOT NULL,
  label_en VARCHAR(128) NULL,
  sort_order INT NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_user_tags_key ON user_tags (key);
CREATE INDEX IF NOT EXISTS ix_user_tags_category ON user_tags (category);

-- 3) user_tag_edges：用户-标签关联
CREATE TABLE IF NOT EXISTS user_tag_edges (
  id VARCHAR(36) PRIMARY KEY,
  user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  tag_id VARCHAR(36) NOT NULL REFERENCES user_tags(id) ON DELETE CASCADE,
  weight DOUBLE PRECISION NOT NULL DEFAULT 1.0,
  source VARCHAR(16) NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT uq_user_tag_edges_user_tag UNIQUE (user_id, tag_id)
);
CREATE INDEX IF NOT EXISTS ix_user_tag_edges_user_id ON user_tag_edges (user_id);
CREATE INDEX IF NOT EXISTS ix_user_tag_edges_tag_id ON user_tag_edges (tag_id);

COMMIT;
