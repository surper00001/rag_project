"""
RAG 包导出。

注意：避免在导入时加载 retrieval 等重模块，防止向量库与 RAG 检索的循环依赖。
"""

from app.core.rag.types import Chunk, RetrievalResult
from app.core.rag.chunking import chunk_text

__all__ = ["Chunk", "RetrievalResult", "chunk_text"]
