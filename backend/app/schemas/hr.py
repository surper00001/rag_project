"""HR API 请求/响应模型（对齐 docs/03-backend-api-and-tasks.md）。"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


# ----- JD 生成 -----


class JobDescriptionGenerateRequest(BaseModel):
    """异步生成 JD：指定关联知识库与可选岗位信息。"""

    knowledge_base_ids: list[str] = Field(..., min_length=1, description="标准/制度知识库 ID 列表")
    job_title: str | None = Field(None, description="岗位名称")
    department: str | None = Field(None, description="部门")
    job_level: str | None = Field(None, description="职级")
    requirements_hint: str | None = Field(None, description="补充要求说明")


class TaskAcceptedResponse(BaseModel):
    task_id: str = Field(..., description="异步任务 ID，轮询 GET /hr/tasks/{task_id}")


# ----- Rubric -----


class RubricCreateRequest(BaseModel):
    name: str
    rubric_json: str = Field(..., description="评分口径 JSON 字符串")
    job_description_id: str | None = None
    pass_threshold: Decimal | None = None
    interview_threshold: Decimal | None = None


class RubricPatchRequest(BaseModel):
    name: str | None = None
    rubric_json: str | None = None
    job_description_id: str | None = None
    pass_threshold: Decimal | None = None
    interview_threshold: Decimal | None = None


class RubricOut(BaseModel):
    id: str
    tenant_id: str
    name: str
    rubric_json: str
    job_description_id: str | None
    pass_threshold: Decimal | None
    interview_threshold: Decimal | None
    created_at: str
    updated_at: str

    model_config = {"from_attributes": False}


# ----- 候选人 / 简历 -----


class CandidateCreateRequest(BaseModel):
    name: str
    email: str | None = None
    phone: str | None = None
    source: str | None = None


class CandidateOut(BaseModel):
    id: str
    tenant_id: str
    name: str
    email: str | None
    phone: str | None
    source: str | None
    created_at: str
    current_status: str | None = None


class ResumeCreateRequest(BaseModel):
    filename: str
    raw_text: str = Field(..., description="简历纯文本（或由上游解析后传入）")


class ResumeOut(BaseModel):
    id: str
    candidate_id: str
    filename: str
    raw_text: str | None
    parse_error: str | None
    parsed_at: str | None
    created_at: str


# ----- 评估 -----


class EvaluationCreateRequest(BaseModel):
    rubric_id: str
    standards_kb_ids: list[str] = Field(..., min_length=1)
    resume_id: str | None = None
    job_description_id: str | None = None


class EvaluationOut(BaseModel):
    id: str
    candidate_id: str
    rubric_id: str
    job_description_id: str | None
    standards_kb_ids: list[str] | None
    evaluation_json: str
    overall_score: Decimal | None
    created_at: str


# ----- 状态 -----


class CandidateStatusRequest(BaseModel):
    to_status: str = Field(..., description="目标状态")
    note: str | None = None
    from_status: str | None = Field(
        None,
        description="源状态；不传则取该候选人最近一条历史 to_status，无历史时为 new",
    )


class OkResponse(BaseModel):
    ok: bool = True


# ----- 任务查询 -----


class HrTaskOut(BaseModel):
    """与 Redis 中 hr:task 结构一致的超集。"""

    task_id: str
    tenant_id: str | None = None
    status: str
    message: str
    progress: int | None = None
    task_kind: str | None = None
    error_code: str | None = None
    repair_hint: str | None = None
    job_description_id: str | None = None
    evaluation_id: str | None = None
    result_preview: dict[str, Any] | None = None
