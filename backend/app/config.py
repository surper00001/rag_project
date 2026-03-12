"""
通过环境变量加载配置，全项目统一入口。
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # API
    app_name: str = "API"
    debug: bool = False

    # PostgreSQL（业务数据 + pgvector 向量）
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_project"

    # LLM（OpenAI 兼容接口，默认阿里百炼 DashScope 兼容模式）
    llm_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    llm_api_key: str = ""
    llm_embedding_model: str = "text-embedding-v2"
    llm_chat_model: str = "qwen-turbo"

    # RAG
    chunk_size: int = 512
    chunk_overlap: int = 64
    retrieval_top_k: int = 5

    # 上下文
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


@lru_cache
def get_settings() -> Settings:
    """获取全局配置单例。"""
    return Settings()
