"""
通过环境变量加载配置，全项目统一入口。字段名与 .env 中的大写键对应。
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # API 基础
    app_name: str = "API"
    debug: bool = False

    # PostgreSQL（业务数据 + pgvector 向量库）
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_project"

    # LLM：OpenAI 兼容接口（默认阿里百炼 DashScope 兼容模式）
    llm_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    llm_api_key: str = ""
    llm_embedding_model: str = "text-embedding-v2"
    llm_chat_model: str = "qwen-turbo"

    # RAG：分块与检索
    chunk_size: int = 512
    chunk_overlap: int = 64
    retrieval_top_k: int = 5
    rerank_enabled: bool = False
    rerank_top_k: int = 5
    rerank_model_or_url: str = ""  # 配置后可在 rerank 模块接入外部精排 API

    # 提示词模板（为空则使用代码内默认）
    system_prompt_template: str = ""
    rag_system_prompt_template: str = ""

    # LangSmith：可选，开启后 LangChain 调用会自动上报 trace
    langsmith_tracing: bool = False
    langsmith_api_key: str = ""
    langsmith_project: str = "default"

    # 对话上下文：单次请求携带的历史消息条数上限
    max_history_messages: int = 20

    # Redis（C 端：refresh token、限流）
    redis_url: str = "redis://localhost:6379/0"

    # JWT 与双 token
    jwt_secret: str = "change-me-in-production"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # 对话/RAG 是否强制登录（C 端可设为 True）
    auth_required: bool = False

    # 限流：每用户/IP 每分钟对话请求数
    rate_limit_chat_per_minute: int = 20

    # 人机验证（Cloudflare Turnstile），为空则跳过
    turnstile_site_key: str = ""
    turnstile_secret_key: str = ""

    # 认证限流：登录/验证码发送（每分钟）
    rate_limit_auth_per_minute: int = 10
    rate_limit_email_code_send_per_minute: int = 5

    # 邮件验证码配置
    email_code_ttl_seconds: int = 300
    email_code_resend_seconds: int = 60
    email_code_daily_limit: int = 20

    # 邮件发送 provider（smtp | aliyun_dm | tencent_ses）
    email_provider: str = "smtp"
    email_from: str = "no-reply@example.com"

    # SMTP provider 配置
    smtp_host: str = ""
    smtp_port: int = 465
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_use_ssl: bool = True

    # 云厂商邮件 provider 预留配置（阶段2实现）
    aliyun_dm_access_key_id: str = ""
    aliyun_dm_access_key_secret: str = ""
    aliyun_dm_account_name: str = ""
    tencent_ses_secret_id: str = ""
    tencent_ses_secret_key: str = ""
    tencent_ses_region: str = "ap-guangzhou"
    tencent_ses_from_email_address: str = ""
    tencent_ses_template_id: int = 0

    # 知识库入库：异步入库任务与文件上传
    ingest_task_ttl_seconds: int = 86400  # 任务状态在 Redis 中的 TTL（24 小时）
    ingest_upload_max_file_size: int = 50 * 1024 * 1024  # 单文件上传最大 50MB
    ingest_upload_temp_dir: str = "data/upload_tmp"  # 分片临时目录（相对项目根或绝对路径）
    ingest_upload_part_size_min: int = 5 * 1024 * 1024  # 分片最小 5MB
    ingest_upload_part_size_max: int = 100 * 1024 * 1024  # 分片最大 100MB
    ingest_upload_max_parts: int = 10000  # 单次上传最多分片数
    ingest_upload_ttl_seconds: int = 86400  # 未完成的分片上传元数据 TTL（24 小时）

    # 管理员初始化：环境变量种子账号（可选）
    # 配置后，启动时若用户不存在则创建；若存在则仅确保 is_admin=true（不覆盖密码）
    admin_seed_username: str = ""
    admin_seed_password: str = ""
    admin_seed_email: str = ""

    # HR 异步任务（Redis 状态 TTL，默认与入库任务一致）
    hr_task_ttl_seconds: int = 86400

    # Hybrid 检索：向量与关键词融合权重（见 docs/04-rag-strategy.md）
    hybrid_vector_weight: float = 0.6
    hybrid_keyword_weight: float = 0.4
    hybrid_keyword_top_n: int = 10
    hybrid_vector_top_n: int = 10


@lru_cache
def get_settings() -> Settings:
    """获取全局配置单例。"""
    return Settings()
