"""
LLM 抽象层：OpenAI 兼容接口（如阿里百炼 DashScope）。
支持非流式/流式调用，并提供 LangChain ChatOpenAI 封装供 RAG 链使用。
"""
from openai import AsyncOpenAI
from langchain_openai import ChatOpenAI
from app.config import get_settings

_settings = get_settings()
_client: AsyncOpenAI | None = None
_langchain_llm: ChatOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    """获取 OpenAI 兼容客户端单例（base_url 可指向 DashScope 等）。"""
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=_settings.llm_api_key, base_url=_settings.llm_base_url)
    return _client


def get_langchain_chat_llm() -> ChatOpenAI:
    """
    返回 LangChain ChatOpenAI 实例，用于 RAG 链的 invoke/astream。
    openai_api_base 指向配置的 llm_base_url，可对接任意 OpenAI 兼容服务。
    """
    global _langchain_llm
    if _langchain_llm is None:
        _langchain_llm = ChatOpenAI(
            model=_settings.llm_chat_model,
            openai_api_key=_settings.llm_api_key or "dummy",
            openai_api_base=_settings.llm_base_url,
            temperature=0.7,
        )
    return _langchain_llm


async def chat_completion(
    messages: list[dict[str, str]],
    stream: bool = False,
):
    """
    调用 OpenAI 兼容的对话接口。
    messages 格式为 [{"role":"user"|"assistant"|"system", "content":"..."}, ...]。
    未配置 API Key 时返回占位文案，便于本地联调。
    """
    if not _settings.llm_api_key:
        # 开发友好：未配置 LLM 时仍可走通 /chat，返回占位回复
        last = next((m for m in reversed(messages) if m.get("role") == "user"), None) if messages else None
        user_text = (last or {}).get("content", "")
        return f"[LLM not configured] You said: {user_text}".strip()
    client = _get_client()
    model = _settings.llm_chat_model
    if stream:
        return await client.chat.completions.create(
            model=model,
            messages=messages,
            stream=True,
        )
    resp = await client.chat.completions.create(
        model=model,
        messages=messages,
    )
    choice = resp.choices[0] if resp.choices else None
    if choice and choice.message:
        return choice.message.content or ""
    return ""
