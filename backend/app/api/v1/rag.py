"""RAG API：POST /api/v1/rag/query，仅检索不调用 LLM。"""
from fastapi import APIRouter
from app.schemas.rag import RAGQueryRequest, RAGQueryResponse
from app.services.rag import rag_query

router = APIRouter()


@router.post("/rag/query", response_model=RAGQueryResponse, summary="RAG 检索", description="按查询文本在指定知识库中检索相关片段，仅返回检索结果，不调用大模型生成。")
async def rag_query_endpoint(body: RAGQueryRequest):
    """仅做 RAG 检索，不调用 LLM。"""
    chunks = await rag_query(
        query=body.query,
        top_k=body.top_k,
        knowledge_base_id=body.knowledge_base_id,
    )
    return RAGQueryResponse(chunks=chunks)
