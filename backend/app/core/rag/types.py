"""RAG 相关类型：分块 Chunk、检索结果 RetrievalResult。"""
from dataclasses import dataclass


@dataclass
class Chunk:
    """单个文本分块。"""
    id: str
    text: str
    metadata: dict | None = None


@dataclass
class RetrievalResult:
    """检索到的一条结果（含相似度分数）。"""
    id: str
    text: str
    score: float
    metadata: dict | None = None
