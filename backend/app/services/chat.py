"""对话服务：加载上下文 + 可选 RAG + 调用 LLM，结果落库。"""
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import get_settings
from app.models.conversation import Conversation
from app.models.message import Message
from app.services.context import get_conversation_context
from app.services.rag import rag_query
from app.core.llm import chat_completion


async def chat(
    db: AsyncSession,
    messages: list[dict[str, str]],
    conversation_id: str | None = None,
    use_rag: bool = True,
    stream: bool = False,
) -> tuple[str, str, str]:
    """
    执行对话：加载历史上下文、可选 RAG 检索、调用 LLM、持久化消息。
    返回 (助手回复内容, conversation_id, message_id)。
    """
    settings = get_settings()
    # 未配置 LLM 时跳过 RAG，避免调用 embedding 接口
    if not settings.llm_api_key:
        use_rag = False
    if not conversation_id:
        conv = Conversation(title="New conversation")
        db.add(conv)
        await db.flush()
        conversation_id = conv.id
        llm_messages = list(messages)
    else:
        history = await get_conversation_context(db, conversation_id)
        llm_messages = history + [messages[-1]] if messages else history

    if use_rag and llm_messages:
        last = llm_messages[-1]
        last_content = last.get("content", "") if isinstance(last, dict) else ""
        if last_content:
            chunks = await rag_query(last_content, top_k=settings.retrieval_top_k)
            if chunks:
                context = "\n\n".join(c.text for c in chunks)
                system = "Answer based on the following context.\n\nContext:\n" + context
                if llm_messages and llm_messages[0].get("role") != "system":
                    llm_messages = [{"role": "system", "content": system}] + llm_messages
                else:
                    llm_messages = [{"role": "system", "content": system}] + llm_messages[1:]

    user_msg = llm_messages[-1] if llm_messages else {"role": "user", "content": ""}
    user_content = user_msg.get("content", "") if isinstance(user_msg, dict) else ""

    user_message = Message(
        conversation_id=conversation_id,
        role="user",
        content=user_content,
    )
    db.add(user_message)
    await db.flush()

    content = await chat_completion(llm_messages, stream=False)
    if not isinstance(content, str):
        content = str(content)

    assistant_message = Message(
        conversation_id=conversation_id,
        role="assistant",
        content=content,
    )
    db.add(assistant_message)
    await db.flush()

    return content, conversation_id, assistant_message.id
