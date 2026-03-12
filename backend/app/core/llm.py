"""LLM 抽象（OpenAI 兼容接口）；支持非流式与可选流式。"""
from openai import AsyncOpenAI
from app.config import get_settings

_settings = get_settings()
_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    """获取 OpenAI 兼容客户端（如阿里百炼）。"""
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=_settings.llm_api_key, base_url=_settings.llm_base_url)
    return _client


async def chat_completion(
    messages: list[dict[str, str]],
    stream: bool = False,
):
    """调用 OpenAI 兼容的对话接口；messages 格式为 [{"role":"user","content":"..."}, ...]。"""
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
