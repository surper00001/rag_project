"""分块策略：固定长度 + 重叠（可插拔）。"""
from app.config import get_settings
from app.core.rag.types import Chunk
import uuid


def chunk_text(text: str, chunk_size: int | None = None, chunk_overlap: int | None = None) -> list[Chunk]:
    """将长文本按固定大小与重叠切分为多个 Chunk。"""
    settings = get_settings()
    size = chunk_size or settings.chunk_size
    overlap = chunk_overlap or settings.chunk_overlap
    chunks: list[Chunk] = []
    start = 0
    index = 0
    while start < len(text):
        end = start + size
        piece = text[start:end]
        if piece.strip():
            chunks.append(
                Chunk(
                    id=str(uuid.uuid4()),
                    text=piece.strip(),
                    metadata={"chunk_index": index},
                )
            )
            index += 1
        start = end - overlap if overlap < size else end
    return chunks
