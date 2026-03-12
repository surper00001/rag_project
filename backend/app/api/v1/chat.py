"""对话 API：POST /api/v1/chat。可选鉴权 + 限流（C 端开启时生效）。"""
from fastapi import APIRouter, Depends, Request, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db, _get_user_from_token
from app.config import get_settings
from app.core.rate_limit import check_rate_limit_chat
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse, ChatMessage
from app.services.chat import chat

router = APIRouter()


async def chat_guard(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User | None:
    settings = get_settings()
    user = await _get_user_from_token(
        request.headers.get("Authorization"),
        db,
    )
    if settings.auth_required and not user:
        from fastapi import HTTPException
        raise HTTPException(status_code=401, detail="Not authenticated")
    identifier = user.id if user else (request.client.host or "anonymous")
    allowed, count = await check_rate_limit_chat(identifier)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Too many requests",
        )
    return user


@router.post("/chat", response_model=ChatResponse, summary="对话", description="基于上下文与可选 RAG 调用 LLM 生成回复并落库；受限流控制；按配置决定是否要求登录。")
async def chat_endpoint(
    body: ChatRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _user: User | None = Depends(chat_guard),
):
    """对话：上下文 + 可选 RAG + LLM，结果落库；限流；按配置要求登录。"""
    messages = [{"role": m.role, "content": m.content} for m in body.messages]
    content, conversation_id, message_id = await chat(
        db,
        messages=messages,
        conversation_id=body.conversation_id,
        use_rag=True,
        stream=False,
    )
    return ChatResponse(
        message=ChatMessage(
            id=message_id,
            role="assistant",
            content=content,
        ),
        done=True,
    )
