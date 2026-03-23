"""
向量嵌入抽象：OpenAI 兼容接口（如 DashScope text-embedding），可替换为其他厂商。
"""
from openai import AsyncOpenAI
from app.config import get_settings

# 与 pgvector 表维度一致，未配置 API Key 时返回零向量避免维度不匹配
EMBEDDING_FALLBACK_DIM = 1536

_settings = get_settings()
_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    """获取 OpenAI 兼容的 embedding 客户端单例。"""
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=_settings.llm_api_key, base_url=_settings.llm_base_url)
    return _client


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """对文本列表做向量化，返回嵌入向量列表。未配置 Key 时返回与 pgvector 同维的零向量。"""
    if not texts:
        return []
    if not _settings.llm_api_key:
        return [[0.0] * EMBEDDING_FALLBACK_DIM for _ in texts]
    client = _get_client()
    model = _settings.llm_embedding_model
    resp = await client.embeddings.create(input=texts, model=model)
    return [d.embedding for d in sorted(resp.data, key=lambda x: x.index)]


async def embed_query(query: str) -> list[float]:
    """对单条查询文本做向量化。"""
    vectors = await embed_texts([query])
    return vectors[0] if vectors else []
