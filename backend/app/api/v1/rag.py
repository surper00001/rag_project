"""RAG API：POST /api/v1/rag/query，仅检索不调用 LLM。"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, _get_user_from_token
from app.schemas.rag import RAGQueryRequest, RAGQueryResponse
from app.services.rag import rag_query
from app.services.audit_log import write_user_log

router = APIRouter()


@router.post("/rag/query", response_model=RAGQueryResponse, summary="RAG 检索", description="按查询文本在指定知识库中检索相关片段，仅返回检索结果，不调用大模型生成。")
async def rag_query_endpoint(
    body: RAGQueryRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """仅做 RAG 检索，不调用 LLM。"""
    chunks = await rag_query(
        query=body.query,
        top_k=body.top_k,
        knowledge_base_id=body.knowledge_base_id,
    )
    user = await _get_user_from_token(request.headers.get("Authorization"), db)
    await write_user_log(
        db,
        user_id=user.id if user else None,
        action="rag.query",
        request=request,
        status_code=200,
        meta={"knowledge_base_id": body.knowledge_base_id, "top_k": body.top_k},
    )
    return RAGQueryResponse(chunks=chunks)
