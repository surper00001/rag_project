"""
多租户模型（Tenant / UserTenant）。

对应设计文档：docs/01-tenant-and-data-model.md（租户隔离、HR 与知识库均挂在 tenant_id 下）。
MVP 约定：已登录用户通过请求头 X-Tenant-Id 选择当前租户，并必须在 user_tenants 中存在成员关系。
"""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db.base import Base


class Tenant(Base):
    """租户（公司）：HR 业务与知识库均归属某一租户。"""

    __tablename__ = "tenants"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(String(256))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    memberships = relationship("UserTenant", back_populates="tenant")


class UserTenant(Base):
    """
    用户与租户多对多成员关系（文档 opt-multi-hr：同一用户可属于多个租户）。
    唯一约束 (user_id, tenant_id) 防止重复加入。
    """

    __tablename__ = "user_tenants"
    __table_args__ = (UniqueConstraint("user_id", "tenant_id", name="uq_user_tenant"),)

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str | None] = mapped_column(String(64), nullable=True)

    user = relationship("User", back_populates="tenant_memberships")
    tenant = relationship("Tenant", back_populates="memberships")
