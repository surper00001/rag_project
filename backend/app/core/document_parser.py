"""文档解析：将上传的 .txt / .docx / .pdf 转为纯文本，供知识库入库。"""
from __future__ import annotations

import io
from pathlib import Path
from typing import Any

# FastAPI UploadFile 类型仅在上传接口处引用，避免未安装时导入错误
SUPPORTED_EXTENSIONS = {".txt", ".docx", ".pdf"}
SUPPORTED_CONTENT_TYPES = {
    "text/plain",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/pdf",
}


class UnsupportedDocumentError(ValueError):
    """不支持的文件类型或无法解析时抛出。"""
    pass


def _decode_text_bytes(data: bytes) -> str:
    """尝试用 utf-8 解码，失败则尝试常见编码。"""
    for enc in ("utf-8", "gbk", "gb2312", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _extract_pdf_text(data: bytes) -> str:
    """用 PyMuPDF 从 PDF 字节中提取文本（仅支持有文字层的 PDF）。"""
    try:
        import fitz
    except ImportError:
        raise UnsupportedDocumentError("未安装 pymupdf，无法解析 .pdf")
    try:
        doc = fitz.open(stream=data, filetype="pdf")
        parts = []
        for page in doc:
            parts.append(page.get_text())
        doc.close()
        text = "\n".join(parts).strip()
        if not text:
            raise UnsupportedDocumentError("PDF 中未提取到文字，可能为扫描件，暂不支持")
        return text
    except UnsupportedDocumentError:
        raise
    except Exception as e:
        raise UnsupportedDocumentError(f"解析 .pdf 失败: {e}") from e


def parse_bytes_to_text(data: bytes, filename: str) -> str:
    """
    根据文件名扩展名将字节内容解析为纯文本。
    支持 .txt、.docx、.pdf；不支持则抛出 UnsupportedDocumentError。
    """
    path = Path(filename)
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise UnsupportedDocumentError(f"不支持的文件类型: {suffix}，仅支持 {SUPPORTED_EXTENSIONS}")
    if suffix == ".txt":
        return _decode_text_bytes(data)
    if suffix == ".docx":
        try:
            from docx import Document
        except ImportError:
            raise UnsupportedDocumentError("未安装 python-docx，无法解析 .docx")
        try:
            doc = Document(io.BytesIO(data))
            return "\n".join(p.text for p in doc.paragraphs).strip()
        except Exception as e:
            raise UnsupportedDocumentError(f"解析 .docx 失败: {e}") from e
    if suffix == ".pdf":
        return _extract_pdf_text(data)
    raise UnsupportedDocumentError(f"不支持的文件类型: {suffix}")


def parse_path_to_text(path: Path) -> str:
    """从本地文件路径解析文本，扩展名规则同 parse_bytes_to_text。"""
    data = path.read_bytes()
    return parse_bytes_to_text(data, path.name)


async def parse_file_to_text(file: Any) -> str:
    """
    将 FastAPI UploadFile 解析为纯文本。
    按 content_type 或扩展名选择解析方式；不支持则抛出 UnsupportedDocumentError。
    """
    filename = getattr(file, "filename", "") or ""
    path = Path(filename)
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise UnsupportedDocumentError(f"不支持的文件类型: {suffix}，仅支持 {SUPPORTED_EXTENSIONS}")
    data = await file.read()
    return parse_bytes_to_text(data, filename)
