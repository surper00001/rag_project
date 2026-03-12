"""上下文服务：从 PG 加载会话历史，供 LLM 作为上下文。"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import get_settings
from app.models.message import Message


async def get_conversation_context(
    db: AsyncSession,
    conversation_id: str,
    max_messages: int | None = None,
) -> list[dict[str, str]]:
    """返回最近若干条消息，格式为 [{"role":"user","content":"..."}, ...]，供 LLM 使用。"""
    settings = get_settings()
    limit = max_messages or settings.max_history_messages
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
        .limit(limit)
    )
    messages = result.scalars().all()
    return [{"role": m.role, "content": m.content} for m in messages]
