"""知识库 API：创建、列表、文档入库、文件上传、异步入库任务、分片上传。"""
from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from app.api.deps import get_db, _get_user_from_token
from app.config import get_settings
from app.core.document_parser import (
    UnsupportedDocumentError,
    parse_bytes_to_text,
    parse_path_to_text,
)
from app.core.redis_client import redis_delete, redis_get_json, redis_set_json
from app.models.knowledge import KnowledgeBase
from app.services.audit_log import write_user_log
from app.services.knowledge_base import create_knowledge_base, ingest_document
from app.services.ingest_task import (
    INGEST_TASK_KEY_PREFIX,
    schedule_ingest_task,
)

router = APIRouter()

# ---------- 请求体模型 ----------


class CreateKBRequest(BaseModel):
    """创建知识库请求"""

    name: str = Field(..., description="知识库名称")


class IngestDocumentRequest(BaseModel):
    """文档入库请求（JSON 文本）"""

    knowledge_base_id: str = Field(..., description="目标知识库 ID")
    name: str = Field(..., description="文档名称")
    text: str = Field(..., description="文档文本内容")
    path: str | None = Field(None, description="文档路径或来源标识，可选")


class UploadInitRequest(BaseModel):
    """分片上传初始化请求"""

    knowledge_base_id: str = Field(..., description="目标知识库 ID")
    name: str | None = Field(None, description="文档名称，可选，complete 时可用 filename")
    filename: str | None = Field(None, description="最终文件名（含扩展名），用于合并后解析类型")


class UploadCompleteRequest(BaseModel):
    """分片上传完成请求"""

    upload_id: str = Field(..., description="初始化返回的 upload_id")


# ---------- 辅助 ----------

INGEST_UPLOAD_KEY_PREFIX = "ingest:upload:"


def _get_upload_temp_dir() -> Path:
    p = Path(get_settings().ingest_upload_temp_dir)
    if not p.is_absolute():
        p = Path.cwd() / p
    p.mkdir(parents=True, exist_ok=True)
    return p


async def _ensure_kb_exists(db: AsyncSession, knowledge_base_id: str) -> None:
    r = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == knowledge_base_id))
    if r.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="知识库不存在")


# ---------- 创建、列表、同步入库（保留原样） ----------


@router.post("/knowledge", summary="创建知识库", description="新建一个知识库，返回 id、名称与创建时间。")
async def create_kb(
    body: CreateKBRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """创建新知识库。"""
    kb = await create_knowledge_base(db, name=body.name)
    await db.refresh(kb)
    user = await _get_user_from_token(request.headers.get("Authorization"), db)
    await write_user_log(
        db,
        user_id=user.id if user else None,
        action="knowledge.create",
        request=request,
        status_code=200,
        meta={"knowledge_base_id": kb.id, "name": kb.name},
    )
    return {"id": kb.id, "name": kb.name, "created_at": kb.created_at.isoformat()}


@router.get("/knowledge", summary="知识库列表", description="获取所有知识库列表，按创建时间倒序。")
async def list_kbs(request: Request, db: AsyncSession = Depends(get_db)):
    """列出所有知识库。"""
    r = await db.execute(select(KnowledgeBase).order_by(KnowledgeBase.created_at.desc()))
    bases = r.scalars().all()
    user = await _get_user_from_token(request.headers.get("Authorization"), db)
    await write_user_log(
        db,
        user_id=user.id if user else None,
        action="knowledge.list",
        request=request,
        status_code=200,
        meta={"count": len(bases)},
    )
    return [
        {"id": b.id, "name": b.name, "created_at": b.created_at.isoformat()}
        for b in bases
    ]


@router.post("/knowledge/ingest", summary="文档入库（JSON）", description="将文档分块、向量化后写入向量库与 PG 元数据。")
async def ingest_doc(
    body: IngestDocumentRequest,
    request: Request,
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
    user = await _get_user_from_token(request.headers.get("Authorization"), db)
    await write_user_log(
        db,
        user_id=user.id if user else None,
        action="knowledge.ingest_json",
        request=request,
        status_code=200,
        meta={"knowledge_base_id": body.knowledge_base_id, "document_id": doc.id, "name": doc.name},
    )
    return {"id": doc.id, "name": doc.name, "status": doc.status}


# ---------- 单文件上传 -> 异步入库 ----------


@router.post(
    "/knowledge/ingest/upload",
    summary="文档入库（上传文件）",
    description="上传 .txt/.docx 文件，后端解析后异步入库，返回 task_id 供轮询进度。",
    status_code=202,
)
async def ingest_upload(
    request: Request,
    file: UploadFile = File(..., description="文件（.txt 或 .docx）"),
    knowledge_base_id: str = Form(..., description="目标知识库 ID"),
    name: str | None = Form(None, description="文档名称，不传则用文件名"),
    db: AsyncSession = Depends(get_db),
):
    """上传单文件，解析后异步入库，返回 task_id。"""
    settings = get_settings()
    await _ensure_kb_exists(db, knowledge_base_id)
    data = await file.read()
    if len(data) > settings.ingest_upload_max_file_size:
        raise HTTPException(
            status_code=400,
            detail=f"文件超过限制（最大 {settings.ingest_upload_max_file_size // (1024*1024)}MB）",
        )
    try:
        text = parse_bytes_to_text(data, file.filename or "document.txt")
    except UnsupportedDocumentError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    doc_name = name or (file.filename or "未命名")
    task_id = schedule_ingest_task(
        knowledge_base_id=knowledge_base_id,
        name=doc_name,
        text=text,
        path=file.filename,
    )
    await redis_set_json(
        f"{INGEST_TASK_KEY_PREFIX}{task_id}",
        {
            "task_id": task_id,
            "status": "pending",
            "message": "任务已创建，正在排队",
            "progress": 0,
        },
        ttl_seconds=settings.ingest_task_ttl_seconds,
    )
    user = await _get_user_from_token(request.headers.get("Authorization"), db) if request is not None else None
    if request is not None:
        await write_user_log(
            db,
            user_id=user.id if user else None,
            action="knowledge.ingest_upload",
            request=request,
            status_code=202,
            meta={"knowledge_base_id": knowledge_base_id, "task_id": task_id, "filename": file.filename, "name": doc_name},
        )
    return {"task_id": task_id}


# ---------- 入库任务状态查询 ----------


@router.get(
    "/knowledge/ingest/tasks/{task_id}",
    summary="查询入库任务状态",
    description="轮询异步入库任务状态与进度。",
)
async def get_ingest_task(task_id: str, request: Request, db: AsyncSession = Depends(get_db)):
    """返回任务状态：status、progress、message、document_id（完成时）、error（失败时）。"""
    data = await redis_get_json(f"{INGEST_TASK_KEY_PREFIX}{task_id}")
    if data is None:
        raise HTTPException(status_code=404, detail="任务不存在或已过期")
    user = await _get_user_from_token(request.headers.get("Authorization"), db)
    await write_user_log(
        db,
        user_id=user.id if user else None,
        action="knowledge.ingest_task_status",
        request=request,
        status_code=200,
        meta={"task_id": task_id, "status": data.get("status")},
    )
    return data


# ---------- 分片上传：init / parts / complete / abort ----------


@router.post(
    "/knowledge/ingest/upload/init",
    summary="分片上传初始化",
    description="创建一次分片上传，返回 upload_id；后续按 part_number 上传分片，最后 complete。",
)
async def upload_init(body: UploadInitRequest, request: Request, db: AsyncSession = Depends(get_db)):
    """初始化分片上传，返回 upload_id 与过期时间。"""
    await _ensure_kb_exists(db, body.knowledge_base_id)
    settings = get_settings()
    upload_id = str(uuid.uuid4())
    temp_base = _get_upload_temp_dir()
    (temp_base / upload_id).mkdir(parents=True, exist_ok=True)
    meta = {
        "upload_id": upload_id,
        "knowledge_base_id": body.knowledge_base_id,
        "name": body.name,
        "filename": body.filename or (body.name or "document.txt"),
        "parts": [],
    }
    await redis_set_json(
        f"{INGEST_UPLOAD_KEY_PREFIX}{upload_id}",
        meta,
        ttl_seconds=settings.ingest_upload_ttl_seconds,
    )
    user = await _get_user_from_token(request.headers.get("Authorization"), db)
    await write_user_log(
        db,
        user_id=user.id if user else None,
        action="knowledge.upload_init",
        request=request,
        status_code=200,
        meta={"knowledge_base_id": body.knowledge_base_id, "upload_id": upload_id, "filename": meta.get("filename")},
    )
    return {
        "upload_id": upload_id,
        "expires_at": f"TTL {settings.ingest_upload_ttl_seconds}s",
    }


@router.put(
    "/knowledge/ingest/upload/parts/{upload_id}/{part_number}",
    summary="上传分片",
    description="上传单个分片，body 为二进制内容；part_number 从 1 开始。",
)
async def upload_part(
    upload_id: str,
    part_number: int,
    body: bytes,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """接收一个分片，写入临时目录并记录到 Redis。"""
    settings = get_settings()
    if part_number < 1 or part_number > settings.ingest_upload_max_parts:
        raise HTTPException(status_code=400, detail="part_number 超出范围")
    size = len(body)
    if size > settings.ingest_upload_part_size_max:
        raise HTTPException(
            status_code=400,
            detail=f"分片大小不得大于 {settings.ingest_upload_part_size_max // (1024*1024)}MB",
        )
    meta = await redis_get_json(f"{INGEST_UPLOAD_KEY_PREFIX}{upload_id}")
    if meta is None:
        raise HTTPException(status_code=404, detail="upload_id 不存在或已过期")
    temp_base = _get_upload_temp_dir()
    part_path = temp_base / upload_id / f"{part_number}.part"
    part_path.write_bytes(body)
    if part_number not in meta["parts"]:
        meta["parts"] = sorted(meta["parts"] + [part_number])
        await redis_set_json(
            f"{INGEST_UPLOAD_KEY_PREFIX}{upload_id}",
            meta,
            ttl_seconds=settings.ingest_upload_ttl_seconds,
        )
    user = await _get_user_from_token(request.headers.get("Authorization"), db)
    await write_user_log(
        db,
        user_id=user.id if user else None,
        action="knowledge.upload_part",
        request=request,
        status_code=200,
        meta={"upload_id": upload_id, "part_number": part_number, "size": len(body)},
    )
    return {"upload_id": upload_id, "part_number": part_number}


@router.post(
    "/knowledge/ingest/upload/complete",
    summary="分片上传完成",
    description="合并所有分片、解析并创建异步入库任务，返回 task_id。",
    status_code=202,
)
async def upload_complete(body: UploadCompleteRequest, request: Request, db: AsyncSession = Depends(get_db)):
    """合并分片为单文件，解析后异步入库，返回 task_id。"""
    upload_id = body.upload_id
    meta = await redis_get_json(f"{INGEST_UPLOAD_KEY_PREFIX}{upload_id}")
    if meta is None:
        raise HTTPException(status_code=404, detail="upload_id 不存在或已过期")
    temp_base = _get_upload_temp_dir()
    upload_dir = temp_base / upload_id
    if not upload_dir.is_dir():
        raise HTTPException(status_code=404, detail="分片目录不存在")
    parts = meta.get("parts") or []
    if not parts:
        raise HTTPException(status_code=400, detail="没有上传任何分片")
    parts_sorted = sorted(parts)
    filename = meta.get("filename") or "document.txt"
    merged_path = upload_dir / filename
    with open(merged_path, "wb") as out:
        for pn in parts_sorted:
            part_path = upload_dir / f"{pn}.part"
            if not part_path.is_file():
                raise HTTPException(status_code=400, detail=f"分片 {pn} 缺失")
            out.write(part_path.read_bytes())
    try:
        text = parse_path_to_text(merged_path)
    except UnsupportedDocumentError as e:
        shutil.rmtree(upload_dir, ignore_errors=True)
        await redis_delete(f"{INGEST_UPLOAD_KEY_PREFIX}{upload_id}")
        raise HTTPException(status_code=400, detail=str(e)) from e
    # 合并后删除临时文件再创建任务，避免占用磁盘
    shutil.rmtree(upload_dir, ignore_errors=True)
    await redis_delete(f"{INGEST_UPLOAD_KEY_PREFIX}{upload_id}")
    task_id = schedule_ingest_task(
        knowledge_base_id=meta["knowledge_base_id"],
        name=meta.get("name") or filename,
        text=text,
        path=filename,
    )
    settings = get_settings()
    await redis_set_json(
        f"{INGEST_TASK_KEY_PREFIX}{task_id}",
        {
            "task_id": task_id,
            "status": "pending",
            "message": "任务已创建，正在排队",
            "progress": 0,
        },
        ttl_seconds=settings.ingest_task_ttl_seconds,
    )
    user = await _get_user_from_token(request.headers.get("Authorization"), db)
    await write_user_log(
        db,
        user_id=user.id if user else None,
        action="knowledge.upload_complete",
        request=request,
        status_code=202,
        meta={"upload_id": upload_id, "task_id": task_id, "knowledge_base_id": meta.get("knowledge_base_id"), "filename": filename},
    )
    return {"task_id": task_id}


@router.delete(
    "/knowledge/ingest/upload/{upload_id}",
    summary="放弃分片上传",
    description="删除 upload_id 对应的分片与元数据。",
)
async def upload_abort(upload_id: str, request: Request, db: AsyncSession = Depends(get_db)):
    """放弃上传，删除 Redis 与临时分片文件。"""
    meta = await redis_get_json(f"{INGEST_UPLOAD_KEY_PREFIX}{upload_id}")
    await redis_delete(f"{INGEST_UPLOAD_KEY_PREFIX}{upload_id}")
    temp_base = _get_upload_temp_dir()
    upload_dir = temp_base / upload_id
    if upload_dir.is_dir():
        shutil.rmtree(upload_dir, ignore_errors=True)
    user = await _get_user_from_token(request.headers.get("Authorization"), db)
    await write_user_log(
        db,
        user_id=user.id if user else None,
        action="knowledge.upload_abort",
        request=request,
        status_code=200,
        meta={"upload_id": upload_id, "knowledge_base_id": (meta or {}).get("knowledge_base_id")},
    )
    return {"ok": True}
