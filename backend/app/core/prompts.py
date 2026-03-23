"""
提示词模板管理：从配置加载或使用默认；支持 LangChain PromptTemplate。
供 RAG 链与对话服务使用，避免在业务代码中硬编码提示文案。
"""
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from app.config import get_settings

# 默认 RAG 系统提示：要求模型基于给定上下文回答；{user_profile_context} 为当前用户画像摘要，无则传「（无）」退化为通用
DEFAULT_RAG_SYSTEM_TEMPLATE = """Answer based on the following context. Use the user profile only for personalization; do not invent facts about the user.

Context:
{context}

User profile (if "（无）" or empty, ignore):
{user_profile_context}"""

# 默认通用系统提示（无 RAG 时可选）
DEFAULT_SYSTEM_TEMPLATE = "You are a helpful assistant."


def get_rag_system_prompt_template() -> str:
    """返回 RAG 使用的 system 提示模板字符串；若配置为空则用默认模板（含 {context}、{user_profile_context} 占位）。"""
    settings = get_settings()
    template = settings.rag_system_prompt_template.strip() or DEFAULT_RAG_SYSTEM_TEMPLATE
    if "{user_profile_context}" not in template:
        template = template.rstrip() + "\n\nUser profile (if empty ignore): {user_profile_context}"
    return template


def get_system_prompt_template() -> str:
    """返回通用系统提示模板字符串，用于非 RAG 场景。"""
    settings = get_settings()
    return settings.system_prompt_template.strip() or DEFAULT_SYSTEM_TEMPLATE


def build_rag_system_message(context: str) -> str:
    """用当前配置的 RAG 模板渲染 system 内容，传入已拼接好的 context 文本。"""
    template = get_rag_system_prompt_template()
    return template.format(context=context)


def get_rag_chat_prompt_template():
    """
    返回 LangChain ChatPromptTemplate：system 含 {context}，中间为可选历史消息占位，最后为 {question}。
    用于 RAG 链的 invoke/stream 调用。
    """
    template = get_rag_system_prompt_template()
    return ChatPromptTemplate.from_messages([
        ("system", template),
        MessagesPlaceholder(variable_name="chat_history", optional=True),
        ("human", "{question}"),
    ])
