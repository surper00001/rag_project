"""用户标签字典与用户-标签关联（显式/隐式、权重）。"""
import uuid
from datetime import datetime

from sqlalchemy import String, Float, DateTime, ForeignKey, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base


class UserTag(Base):
    """标签字典表：内置 + 可选自定义，用于目标/水平/薄弱项/偏好/兴趣等。"""

    __tablename__ = "user_tags"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    category: Mapped[str] = mapped_column(String(32), index=True)  # goal, level, weakness, preference, interest, etc.
    label_zh: Mapped[str] = mapped_column(String(128))
    label_en: Mapped[str | None] = mapped_column(String(128), nullable=True)
    sort_order: Mapped[int] = mapped_column(default=0)


class UserTagEdge(Base):
    """用户-标签关联：权重与来源（显式/隐式），支持定期更新。"""

    __tablename__ = "user_tag_edges"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    tag_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("user_tags.id", ondelete="CASCADE"), index=True
    )
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    source: Mapped[str] = mapped_column(String(16))  # explicit | implicit
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (UniqueConstraint("user_id", "tag_id", name="uq_user_tag_edges_user_tag"),)
