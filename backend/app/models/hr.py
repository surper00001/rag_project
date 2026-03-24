"""
HR 业务域 ORM 模型。

对应设计文档：docs/01-tenant-and-data-model.md（表字段概念）、docs/03-backend-api-and-tasks.md（端点与落库对象）。
所有表均带 tenant_id，服务端必须在写入前校验资源归属，跨租户访问返回 403（见 docs/01 访问校验规则）。
"""
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db.base import Base


class HrJobDescription(Base):
    """岗位描述（DJ）生成结果：输入快照 + 结构化 dj_json + 版本号。"""

    __tablename__ = "hr_job_descriptions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), index=True
    )
    job_title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    department: Mapped[str | None] = mapped_column(String(256), nullable=True)
    job_level: Mapped[str | None] = mapped_column(String(128), nullable=True)
    input_payload_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    dj_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    dj_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    rubrics = relationship("HrRubric", back_populates="job_description")


class HrRubric(Base):
    """评分口径（Rubric）：结构化 rubric_json 与通过/面试阈值。"""

    __tablename__ = "hr_rubrics"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), index=True
    )
    job_description_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("hr_job_descriptions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(256))
    rubric_json: Mapped[str] = mapped_column(Text)
    pass_threshold: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    interview_threshold: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 4), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    job_description = relationship("HrJobDescription", back_populates="rubrics")
    evaluations = relationship("HrEvaluation", back_populates="rubric")


class HrCandidate(Base):
    """候选人主数据。"""

    __tablename__ = "hr_candidates"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(256))
    email: Mapped[str | None] = mapped_column(String(256), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source: Mapped[str | None] = mapped_column(String(256), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    resumes = relationship("HrResume", back_populates="candidate")
    evaluations = relationship("HrEvaluation", back_populates="candidate")
    status_history = relationship(
        "HrCandidateStatusHistory", back_populates="candidate"
    )


class HrResume(Base):
    """候选人简历：解析后的文本与解析错误信息。"""

    __tablename__ = "hr_resumes"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), index=True
    )
    candidate_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("hr_candidates.id", ondelete="CASCADE"),
        index=True,
    )
    filename: Mapped[str] = mapped_column(String(512))
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    parsed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    parse_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    candidate = relationship("HrCandidate", back_populates="resumes")


class HrEvaluation(Base):
    """初筛评估结果：结构化 evaluation_json 与总分。"""

    __tablename__ = "hr_evaluations"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), index=True
    )
    candidate_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("hr_candidates.id", ondelete="CASCADE"),
        index=True,
    )
    job_description_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("hr_job_descriptions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    job_requirements_snapshot_json: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    rubric_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("hr_rubrics.id", ondelete="RESTRICT"),
        index=True,
    )
    standards_kb_ids: Mapped[list | None] = mapped_column(JSON, nullable=True)
    evaluation_json: Mapped[str] = mapped_column(Text)
    overall_score: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    candidate = relationship("HrCandidate", back_populates="evaluations")
    rubric = relationship("HrRubric", back_populates="evaluations")


class HrCandidateStatusHistory(Base):
    """候选人状态流转历史（可追溯）。"""

    __tablename__ = "hr_candidate_status_history"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), index=True
    )
    candidate_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("hr_candidates.id", ondelete="CASCADE"),
        index=True,
    )
    from_status: Mapped[str] = mapped_column(String(64))
    to_status: Mapped[str] = mapped_column(String(64))
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    candidate = relationship("HrCandidate", back_populates="status_history")
