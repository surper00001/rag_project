"""知识库 API：创建、列表、文档入库。"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, Field
from app.api.deps import get_db
from app.models.knowledge import KnowledgeBase, KnowledgeDocument
from app.services.knowledge_base import create_knowledge_base, ingest_document

router = APIRouter()


class CreateKBRequest(BaseModel):
    """创建知识库请求"""

    name: str = Field(..., description="知识库名称")


class IngestDocumentRequest(BaseModel):
    """文档入库请求"""

    knowledge_base_id: str = Field(..., description="目标知识库 ID")
    name: str = Field(..., description="文档名称")
    text: str = Field(..., description="文档文本内容")
    path: str | None = Field(None, description="文档路径或来源标识，可选")


@router.post("/knowledge", summary="创建知识库", description="新建一个知识库，返回 id、名称与创建时间。")
async def create_kb(
    body: CreateKBRequest,
    db: AsyncSession = Depends(get_db),
):
    """创建新知识库。"""
    kb = await create_knowledge_base(db, name=body.name)
    await db.refresh(kb)
    return {"id": kb.id, "name": kb.name, "created_at": kb.created_at.isoformat()}


@router.get("/knowledge", summary="知识库列表", description="获取所有知识库列表，按创建时间倒序。")
async def list_kbs(db: AsyncSession = Depends(get_db)):
    """列出所有知识库。"""
    r = await db.execute(select(KnowledgeBase).order_by(KnowledgeBase.created_at.desc()))
    bases = r.scalars().all()
    return [
        {"id": b.id, "name": b.name, "created_at": b.created_at.isoformat()}
        for b in bases
    ]


@router.post("/knowledge/ingest", summary="文档入库", description="将文档分块、向量化后写入向量库与 PG 元数据。")
async def ingest_doc(
    body: IngestDocumentRequest,
    db: AsyncSession = Depends(get_db),
):
    """文档入库：分块、向量化、写入向量库与 PG 元数据。"""
    doc = await ingest_document(
        db,
        knowledge_base_id=body.knowledge_base_id,
        name=body.name,
        text=body.text,
        path=body.path,
    )
    await db.refresh(doc)
    return {"id": doc.id, "name": doc.name, "status": doc.status}
