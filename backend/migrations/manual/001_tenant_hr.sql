-- =============================================================================
-- 租户 + HR 业务表结构迁移（与 SQLAlchemy 模型对齐）
--
-- 背景：init_db() 的 create_all 不会 ALTER 已有表；旧库缺少 knowledge_bases.tenant_id
-- 及 tenants / user_tenants / hr_* 时需执行本脚本。
--
-- 执行示例（Docker 内 PostgreSQL，按你的容器名/用户/库名修改）：
--   docker exec -i <postgres容器名> psql -U postgres -d ai_platform < migrations/manual/001_tenant_hr.sql
--
-- WSL 本机 psql：
--   psql "postgresql://postgres:密码@127.0.0.1:5432/库名" -f migrations/manual/001_tenant_hr.sql
--
-- 说明：
-- - 会为「已有 knowledge_bases 且无 tenant_id」的库插入默认租户 ID
--   00000000-0000-4000-8000-000000000001（名称 Default），并把旧 KB 行挂到该租户。
-- - 上线后请用管理员 API 创建正式租户、绑定用户；可按需迁移 KB 归属。
-- - pgvector：请确保已 CREATE EXTENSION vector;（init_db 也会做）。
-- =============================================================================
-- 注意：勿在文件内嵌套 BEGIN/COMMIT，便于 Alembic 与 psql 在同一事务中执行。
-- =============================================================================

-- 扩展（与 init_db 一致，幂等）
CREATE EXTENSION IF NOT EXISTS vector;

-- ---------------------------------------------------------------------------
-- tenants
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tenants (
    id VARCHAR(36) NOT NULL PRIMARY KEY,
    name VARCHAR(256) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL
);

-- 旧 KB 回填用的默认租户（幂等）
INSERT INTO tenants (id, name)
VALUES ('00000000-0000-4000-8000-000000000001', 'Default')
ON CONFLICT (id) DO NOTHING;

-- ---------------------------------------------------------------------------
-- user_tenants
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS user_tenants (
    id VARCHAR(36) NOT NULL PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    tenant_id VARCHAR(36) NOT NULL REFERENCES tenants (id) ON DELETE CASCADE,
    role VARCHAR(64)
);

CREATE INDEX IF NOT EXISTS ix_user_tenants_user_id ON user_tenants (user_id);
CREATE INDEX IF NOT EXISTS ix_user_tenants_tenant_id ON user_tenants (tenant_id);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'uq_user_tenant'
    ) THEN
        ALTER TABLE user_tenants ADD CONSTRAINT uq_user_tenant UNIQUE (user_id, tenant_id);
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- knowledge_bases.tenant_id（仅当表存在且尚无该列时）
-- ---------------------------------------------------------------------------
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.tables
        WHERE table_schema = 'public' AND table_name = 'knowledge_bases'
    ) AND NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'knowledge_bases' AND column_name = 'tenant_id'
    ) THEN
        ALTER TABLE knowledge_bases ADD COLUMN tenant_id VARCHAR(36);
        UPDATE knowledge_bases
        SET tenant_id = '00000000-0000-4000-8000-000000000001'
        WHERE tenant_id IS NULL;
        ALTER TABLE knowledge_bases ALTER COLUMN tenant_id SET NOT NULL;
        IF NOT EXISTS (
            SELECT 1 FROM pg_constraint WHERE conname = 'fk_knowledge_bases_tenant_id'
        ) THEN
            ALTER TABLE knowledge_bases
            ADD CONSTRAINT fk_knowledge_bases_tenant_id
            FOREIGN KEY (tenant_id) REFERENCES tenants (id) ON DELETE CASCADE;
        END IF;
        CREATE INDEX IF NOT EXISTS ix_knowledge_bases_tenant_id ON knowledge_bases (tenant_id);
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- HR 表（依赖 tenants；顺序满足外键）
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS hr_job_descriptions (
    id VARCHAR(36) NOT NULL PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL REFERENCES tenants (id) ON DELETE CASCADE,
    job_title VARCHAR(512),
    department VARCHAR(256),
    job_level VARCHAR(128),
    input_payload_json TEXT,
    dj_json TEXT,
    dj_text TEXT,
    version INTEGER DEFAULT 1 NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_hr_job_descriptions_tenant_id ON hr_job_descriptions (tenant_id);

CREATE TABLE IF NOT EXISTS hr_rubrics (
    id VARCHAR(36) NOT NULL PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL REFERENCES tenants (id) ON DELETE CASCADE,
    job_description_id VARCHAR(36) REFERENCES hr_job_descriptions (id) ON DELETE SET NULL,
    name VARCHAR(256) NOT NULL,
    rubric_json TEXT NOT NULL,
    pass_threshold NUMERIC(10, 4),
    interview_threshold NUMERIC(10, 4),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_hr_rubrics_tenant_id ON hr_rubrics (tenant_id);
CREATE INDEX IF NOT EXISTS ix_hr_rubrics_job_description_id ON hr_rubrics (job_description_id);

CREATE TABLE IF NOT EXISTS hr_candidates (
    id VARCHAR(36) NOT NULL PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL REFERENCES tenants (id) ON DELETE CASCADE,
    name VARCHAR(256) NOT NULL,
    email VARCHAR(256),
    phone VARCHAR(64),
    source VARCHAR(256),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_hr_candidates_tenant_id ON hr_candidates (tenant_id);

CREATE TABLE IF NOT EXISTS hr_resumes (
    id VARCHAR(36) NOT NULL PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL REFERENCES tenants (id) ON DELETE CASCADE,
    candidate_id VARCHAR(36) NOT NULL REFERENCES hr_candidates (id) ON DELETE CASCADE,
    filename VARCHAR(512) NOT NULL,
    raw_text TEXT,
    parsed_at TIMESTAMP WITH TIME ZONE,
    parse_error TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_hr_resumes_tenant_id ON hr_resumes (tenant_id);
CREATE INDEX IF NOT EXISTS ix_hr_resumes_candidate_id ON hr_resumes (candidate_id);

CREATE TABLE IF NOT EXISTS hr_evaluations (
    id VARCHAR(36) NOT NULL PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL REFERENCES tenants (id) ON DELETE CASCADE,
    candidate_id VARCHAR(36) NOT NULL REFERENCES hr_candidates (id) ON DELETE CASCADE,
    job_description_id VARCHAR(36) REFERENCES hr_job_descriptions (id) ON DELETE SET NULL,
    job_requirements_snapshot_json TEXT,
    rubric_id VARCHAR(36) NOT NULL REFERENCES hr_rubrics (id) ON DELETE RESTRICT,
    standards_kb_ids JSONB,
    evaluation_json TEXT NOT NULL,
    overall_score NUMERIC(10, 4),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_hr_evaluations_tenant_id ON hr_evaluations (tenant_id);
CREATE INDEX IF NOT EXISTS ix_hr_evaluations_candidate_id ON hr_evaluations (candidate_id);
CREATE INDEX IF NOT EXISTS ix_hr_evaluations_job_description_id ON hr_evaluations (job_description_id);
CREATE INDEX IF NOT EXISTS ix_hr_evaluations_rubric_id ON hr_evaluations (rubric_id);

CREATE TABLE IF NOT EXISTS hr_candidate_status_history (
    id VARCHAR(36) NOT NULL PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL REFERENCES tenants (id) ON DELETE CASCADE,
    candidate_id VARCHAR(36) NOT NULL REFERENCES hr_candidates (id) ON DELETE CASCADE,
    from_status VARCHAR(64) NOT NULL,
    to_status VARCHAR(64) NOT NULL,
    note TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_hr_candidate_status_history_tenant_id ON hr_candidate_status_history (tenant_id);
CREATE INDEX IF NOT EXISTS ix_hr_candidate_status_history_candidate_id ON hr_candidate_status_history (candidate_id);
