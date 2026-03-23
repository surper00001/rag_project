"""
对话 API：POST /api/v1/chat（一次性）、POST /api/v1/chat/stream（SSE 流式）。
统一经 chat_guard 做鉴权与限流（按配置决定是否必须登录）。
"""
import json
from fastapi import APIRouter, Depends, Request, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db, _get_user_from_token
from app.config import get_settings
from app.core.rate_limit import check_rate_limit_chat
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse, ChatMessage
from app.services.chat import chat, chat_stream
from app.services.audit_log import write_user_log

router = APIRouter()


async def chat_guard(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """鉴权 + 限流：若配置要求登录则校验 JWT；按用户/IP 限制每分钟对话次数。"""
    settings = get_settings()
    user = await _get_user_from_token(
        request.headers.get("Authorization"),
        db,
    )
    if settings.auth_required and not user:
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
    """一次性对话：请求体 messages + 可选 conversation_id，返回助手一条完整回复及 message_id。"""
    messages = [{"role": m.role, "content": m.content} for m in body.messages]
    content, conversation_id, message_id = await chat(
        db,
        messages=messages,
        conversation_id=body.conversation_id,
        use_rag=True,
        stream=False,
        user_id=_user.id if _user else None,
    )
    await write_user_log(
        db,
        user_id=_user.id if _user else None,
        action="chat.request",
        request=request,
        status_code=200,
        meta={"conversation_id": conversation_id, "message_id": message_id},
    )
    return ChatResponse(
        message=ChatMessage(
            id=message_id,
            role="assistant",
            content=content,
        ),
        done=True,
    )


async def _sse_stream(stream_iter, result_ref: dict):
    """
    消费流式迭代器，产出 SSE：每条 data 为 JSON { "content": "..." }；
    流结束后再发一条 { "done": true, "message_id": "..." }。
    """
    async for chunk in stream_iter:
        yield f"data: {json.dumps({'content': chunk})}\n\n"
    yield f"data: {json.dumps({'done': True, 'message_id': result_ref.get('message_id', '')})}\n\n"


@router.post(
    "/chat/stream",
    summary="流式对话",
    description="SSE 流式返回助手回复；每条 event data 为 JSON { content?: string, done?: bool, message_id?: string }。",
)
async def chat_stream_endpoint(
    body: ChatRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _user: User | None = Depends(chat_guard),
):
    """流式对话：与 /chat 相同入参，响应为 text/event-stream，流结束时 result_ref 中写入 message_id 并在最后一条 SSE 带回。"""
    messages = [{"role": m.role, "content": m.content} for m in body.messages]
    stream_iter, conversation_id, result_ref = await chat_stream(
        db,
        messages=messages,
        conversation_id=body.conversation_id,
        use_rag=True,
        knowledge_base_id=None,
        user_id=_user.id if _user else None,
    )
    await write_user_log(
        db,
        user_id=_user.id if _user else None,
        action="chat.stream_start",
        request=request,
        status_code=200,
        meta={"conversation_id": conversation_id},
    )
    return StreamingResponse(
        _sse_stream(stream_iter, result_ref),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Conversation-Id": conversation_id,
        },
    )
