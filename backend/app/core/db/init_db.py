"""创建 pgvector 扩展及所有业务表。"""
from sqlalchemy import text
from app.core.db.base import Base
from app.core.db.session import engine
from app.models import Conversation, Message, KnowledgeBase, KnowledgeDocument, DocumentChunk, User
from app.core.vector.pgvector_store import EmbeddingVector  # noqa: F401


async def init_db() -> None:
    """创建 vector 扩展与表结构；需提前导入所有模型以注册到 Base.metadata。"""
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
