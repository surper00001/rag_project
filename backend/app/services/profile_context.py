"""
根据 user_profiles + user_tag_edges 生成供 LLM 使用的短画像摘要（可控长度，缺省退化为空）。
"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_profile import UserProfile
from app.models.user_tag import UserTag, UserTagEdge

# 摘要最大字符数，避免 prompt 膨胀
MAX_PROFILE_CONTEXT_CHARS = 600


async def get_profile_context_for_prompt(db: AsyncSession, user_id: str | None) -> str:
    """
    为给定用户生成一段短画像摘要，用于注入 RAG 系统提示；
    无 user_id 或未配置画像时返回空字符串（通用模式）。
    """
    if not user_id:
        return ""

    r = await db.execute(select(UserProfile).where(UserProfile.user_id == user_id))
    profile = r.scalar_one_or_none()
    if not profile:
        return ""

    # 拉取该用户的标签边 + 标签信息
    r2 = await db.execute(
        select(UserTagEdge, UserTag)
        .join(UserTag, UserTagEdge.tag_id == UserTag.id)
        .where(UserTagEdge.user_id == user_id)
    )
    rows = r2.all()
    if not rows and not (profile.explicit_profile_json or profile.implicit_profile_json):
        return ""

    # 按 category 分组标签中文名
    by_cat: dict[str, list[str]] = {}
    for _edge, tag in rows:
        by_cat.setdefault(tag.category, []).append(tag.label_zh)

    lines: list[str] = []
    # 显式画像中的 tag_keys / 结构化字段
    explicit = profile.explicit_profile_json or {}
    if by_cat:
        if by_cat.get("goal"):
            lines.append(f"学习目标：{', '.join(by_cat['goal'])}")
        if by_cat.get("level"):
            lines.append(f"当前水平：{', '.join(by_cat['level'])}")
        if by_cat.get("weakness"):
            lines.append(f"薄弱项：{', '.join(by_cat['weakness'])}")
        if by_cat.get("preference"):
            lines.append(f"学习偏好：{', '.join(by_cat['preference'])}")
        if by_cat.get("daily_minutes"):
            lines.append(f"每日时长：{', '.join(by_cat['daily_minutes'])}")
        if by_cat.get("interest"):
            lines.append(f"兴趣领域：{', '.join(by_cat['interest'])}")

    # 可选：explicit 里其他键值（如自定义备注）
    for k, v in explicit.items():
        if k in ("tag_keys",) or not v:
            continue
        if isinstance(v, list):
            lines.append(f"{k}: {', '.join(str(x) for x in v)}")
        else:
            lines.append(f"{k}: {v}")

    if not lines:
        return ""

    text = "\n".join(lines)
    if len(text) > MAX_PROFILE_CONTEXT_CHARS:
        text = text[: MAX_PROFILE_CONTEXT_CHARS - 3] + "..."
    return text.strip()
