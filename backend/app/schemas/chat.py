"""对话相关请求/响应模型，与前端 lib/types/api.ts、lib/schemas/chat.ts 对齐。"""
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """单条对话消息"""

    id: str | None = Field(None, description="消息 ID")
    role: str = Field(..., pattern="^(user|assistant|system)$", description="角色：user / assistant / system")
    content: str = Field(..., description="消息内容")
    createdAt: str | None = Field(None, description="创建时间，可选")


class ChatRequest(BaseModel):
    """对话请求"""

    messages: list[ChatMessage] = Field(..., description="对话消息列表，按时间顺序")
    stream: bool = Field(False, description="是否流式返回，当前实现为 false")
    conversation_id: str | None = Field(None, description="会话 ID，不传则新建会话")


class ChatResponse(BaseModel):
    """对话响应"""

    message: ChatMessage = Field(..., description="助手回复消息")
    done: bool = Field(True, description="是否完成，非流式时为 true")
