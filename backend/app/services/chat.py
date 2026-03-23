"""
对话服务：加载会话历史、可选 RAG（LangChain 链）、调用 LLM，并将用户/助手消息落库。
支持一次性回复（chat）与流式回复（chat_stream）。
"""
from collections.abc import AsyncIterator
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import get_settings
from app.models.conversation import Conversation
from app.models.message import Message
from app.services.context import get_conversation_context
from app.services.profile_context import get_profile_context_for_prompt
from app.core.llm import chat_completion
from app.core.llm_chain import rag_chain_ainvoke, rag_chain_astream


async def chat(
    db: AsyncSession,
    messages: list[dict[str, str]],
    conversation_id: str | None = None,
    use_rag: bool = True,
    stream: bool = False,
    knowledge_base_id: str | None = None,
    user_id: str | None = None,
) -> tuple[str, str, str]:
    """
    执行一轮对话：若无 conversation_id 则新建会话；加载历史；先落库用户消息；
    再按 use_rag 走 RAG 链或裸 LLM；落库助手消息。
    返回 (助手回复内容, conversation_id, message_id)。
    """
    settings = get_settings()
    if not settings.llm_api_key:
        use_rag = False

    # 解析或创建会话，并拿到当前轮用户消息与历史
    if not conversation_id:
        conv = Conversation(title="New conversation")
        db.add(conv)
        await db.flush()
        conversation_id = conv.id
        history: list[dict[str, str]] = []
        last_user = messages[-1] if messages else {"role": "user", "content": ""}
    else:
        history = await get_conversation_context(db, conversation_id)
        last_user = messages[-1] if messages else {"role": "user", "content": ""}

    user_content = last_user.get("content", "") if isinstance(last_user, dict) else ""

    # 先持久化用户消息
    user_message = Message(
        conversation_id=conversation_id,
        role="user",
        content=user_content,
    )
    db.add(user_message)
    await db.flush()

    # 有 RAG 时走 LangChain RAG 链，否则走裸 chat_completion（历史 + 当前用户消息）
    profile_ctx = await get_profile_context_for_prompt(db, user_id) if user_id else ""
    if use_rag:
        content = await rag_chain_ainvoke(
            question=user_content,
            chat_history=history,
            knowledge_base_id=knowledge_base_id,
            user_profile_context=profile_ctx,
        )
    else:
        llm_messages = history + [last_user]
        content = await chat_completion(llm_messages, stream=False)
    if not isinstance(content, str):
        content = str(content)

    # 落库助手回复
    assistant_message = Message(
        conversation_id=conversation_id,
        role="assistant",
        content=content,
    )
    db.add(assistant_message)
    await db.flush()

    return content, conversation_id, assistant_message.id


async def chat_stream(
    db: AsyncSession,
    messages: list[dict[str, str]],
    conversation_id: str | None = None,
    use_rag: bool = True,
    knowledge_base_id: str | None = None,
    user_id: str | None = None,
) -> tuple[AsyncIterator[str], str, dict]:
    """
    流式对话：先落库用户消息；再通过 RAG 链或裸 LLM 流式生成；消费端迭代时逐块返回，
    迭代结束后在内部落库助手消息并写入 result_ref["message_id"]，供 API 在最后一条 SSE 中带回。
    返回 (流式内容迭代器, conversation_id, result_ref)。
    """
    settings = get_settings()
    if not settings.llm_api_key:
        use_rag = False

    if not conversation_id:
        conv = Conversation(title="New conversation")
        db.add(conv)
        await db.flush()
        conversation_id = conv.id
        history = []
        last_user = messages[-1] if messages else {"role": "user", "content": ""}
    else:
        history = await get_conversation_context(db, conversation_id)
        last_user = messages[-1] if messages else {"role": "user", "content": ""}

    user_content = last_user.get("content", "") if isinstance(last_user, dict) else ""

    user_message = Message(
        conversation_id=conversation_id,
        role="user",
        content=user_content,
    )
    db.add(user_message)
    await db.flush()

    # 流式数据源：RAG 链流式 或 裸 OpenAI 流式
    profile_ctx = await get_profile_context_for_prompt(db, user_id) if user_id else ""
    if use_rag:
        stream_iter = rag_chain_astream(
            question=user_content,
            chat_history=history,
            knowledge_base_id=knowledge_base_id,
            user_profile_context=profile_ctx,
        )
    else:
        from app.core.llm import _get_client
        client = _get_client()
        model = settings.llm_chat_model
        llm_messages = history + [last_user]
        stream_resp = await client.chat.completions.create(
            model=model,
            messages=llm_messages,
            stream=True,
        )
        async def _stream_chunks():
            async for chunk in stream_resp:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        stream_iter = _stream_chunks()

    # 供 API 在流结束后读取 message_id 的引用
    result_ref: dict[str, str] = {}

    async def wrapped():
        chunks = []
        async for c in stream_iter:
            chunks.append(c)
            yield c
        full_content = "".join(chunks)
        assistant_message = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=full_content,
        )
        db.add(assistant_message)
        await db.flush()
        result_ref["message_id"] = assistant_message.id

    return (wrapped(), conversation_id, result_ref)
