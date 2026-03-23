"""
RAG Chain（LCEL 风格）：检索 -> 拼 context -> Prompt -> LLM。
提供 invoke（一次性返回）与 stream（流式返回），供对话服务调用。
"""
from collections.abc import AsyncIterator
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from app.config import get_settings
from app.core.llm import get_langchain_chat_llm
from app.core.prompts import get_rag_chat_prompt_template
from app.services.rag import rag_query


def _format_docs(docs: list[Document]) -> str:
    """将检索到的 Document 列表按 page_content 拼接为一段上下文字符串。"""
    return "\n\n".join(doc.page_content for doc in docs)


class AppRetriever(BaseRetriever):
    """
    封装现有 rag_query，将结果转为 LangChain Document。
    可用于后续 LCEL 组合（当前 ainvoke/astream 直接调 rag_query，此类保留作扩展用）。
    """

    knowledge_base_id: str | None = None
    top_k: int = 5

    async def _aget_relevant_documents(self, query: str) -> list[Document]:
        chunks = await rag_query(
            query,
            top_k=self.top_k,
            knowledge_base_id=self.knowledge_base_id,
        )
        return [
            Document(
                page_content=c.text,
                metadata={"id": c.id, "score": c.score, **(c.metadata or {})},
            )
            for c in chunks
        ]

    def _get_relevant_documents(self, query: str) -> list[Document]:
        """同步版本仅用于 LangChain 兼容；实际推荐在异步上下文中使用 ainvoke。"""
        import asyncio
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(self._aget_relevant_documents(query))
        raise RuntimeError("Use retriever.ainvoke() from async code")


def _history_to_messages(chat_history: list[dict[str, str]]) -> list[BaseMessage]:
    """将 DB/API 的 [{"role":"user","content":"..."}, ...] 转为 LangChain HumanMessage/AIMessage/SystemMessage 列表。"""
    out: list[BaseMessage] = []
    for m in chat_history:
        role = (m.get("role") or "user").lower()
        content = m.get("content") or ""
        if role == "user":
            out.append(HumanMessage(content=content))
        elif role == "assistant":
            out.append(AIMessage(content=content))
        elif role == "system":
            out.append(SystemMessage(content=content))
    return out


# 无画像时传入模板的占位内容，避免模型编造
_USER_PROFILE_EMPTY_PLACEHOLDER = "（无）"


async def rag_chain_ainvoke(
    question: str,
    chat_history: list[dict[str, str]] | None = None,
    knowledge_base_id: str | None = None,
    user_profile_context: str = "",
) -> str:
    """
    执行 RAG 链：先用 rag_query 检索 -> 拼成 context -> 用模板生成 messages -> 调 LLM 返回完整回复。
    user_profile_context 为空时退化为通用模式（不注入画像）。
    未配置 LLM 时返回占位文案，便于本地联调。
    """
    settings = get_settings()
    if not settings.llm_api_key:
        return f"[LLM not configured] You said: {question}".strip()

    chunks = await rag_query(
        question,
        top_k=settings.retrieval_top_k,
        knowledge_base_id=knowledge_base_id,
    )
    context = "\n\n".join(c.text for c in chunks) if chunks else ""
    profile_block = (user_profile_context or "").strip() or _USER_PROFILE_EMPTY_PLACEHOLDER

    prompt = get_rag_chat_prompt_template()
    history_msgs = _history_to_messages(chat_history or [])
    messages = prompt.invoke({
        "context": context,
        "user_profile_context": profile_block,
        "question": question,
        "chat_history": history_msgs,
    })

    llm = get_langchain_chat_llm()
    resp = await llm.ainvoke(messages)
    return (resp.content or "").strip()


async def rag_chain_astream(
    question: str,
    chat_history: list[dict[str, str]] | None = None,
    knowledge_base_id: str | None = None,
    user_profile_context: str = "",
) -> AsyncIterator[str]:
    """
    流式执行 RAG 链：检索 + 拼 context + 模板 + LLM.astream，逐 token yield 内容。
    user_profile_context 为空时退化为通用模式。
    """
    settings = get_settings()
    if not settings.llm_api_key:
        yield f"[LLM not configured] You said: {question}".strip()
        return

    chunks = await rag_query(
        question,
        top_k=settings.retrieval_top_k,
        knowledge_base_id=knowledge_base_id,
    )
    context = "\n\n".join(c.text for c in chunks) if chunks else ""
    profile_block = (user_profile_context or "").strip() or _USER_PROFILE_EMPTY_PLACEHOLDER

    prompt = get_rag_chat_prompt_template()
    history_msgs = _history_to_messages(chat_history or [])
    messages = prompt.invoke({
        "context": context,
        "user_profile_context": profile_block,
        "question": question,
        "chat_history": history_msgs,
    })

    llm = get_langchain_chat_llm()
    async for chunk in llm.astream(messages):
        if chunk.content:
            yield chunk.content
