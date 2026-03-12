"""RAG 检索相关请求/响应模型。"""
from pydantic import BaseModel, Field


class RAGChunk(BaseModel):
    """检索到的一个文本片段"""

    id: str = Field(..., description="片段 ID")
    text: str = Field(..., description="片段文本内容")
    score: float | None = Field(None, description="与查询的相关度分数，越大越相关")
    metadata: dict | None = Field(None, description="附加元数据")


class RAGQueryRequest(BaseModel):
    """RAG 检索请求"""

    query: str = Field(..., description="查询文本")
    top_k: int = Field(5, description="返回最相关的 top_k 条")
    knowledge_base_id: str | None = Field(None, description="知识库 ID，不传则使用默认或全部")


class RAGQueryResponse(BaseModel):
    """RAG 检索响应"""

    chunks: list[RAGChunk] = Field(..., description="检索到的片段列表")
