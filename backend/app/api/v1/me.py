"""当前用户相关 API：画像、标签（需登录）。"""
from fastapi import APIRouter, Depends
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.user_tag import UserTag, UserTagEdge
from app.schemas.profile import ProfileResponse, TagItem, UpdateProfileRequest
from app.services.implicit_profile import recompute_implicit_profile

router = APIRouter()


@router.get("/me/tags/options", summary="获取可选标签（引导页/设置页用）")
async def get_tag_options(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """返回所有内置标签按 category 分组，供前端展示多选。"""
    r = await db.execute(
        select(UserTag).order_by(UserTag.sort_order, UserTag.key)
    )
    tags = r.scalars().all()
    out: dict[str, list[dict]] = {}
    for t in tags:
        out.setdefault(t.category, []).append({
            "key": t.key,
            "category": t.category,
            "label_zh": t.label_zh,
            "sort_order": t.sort_order,
        })
    return out


@router.get("/me/profile", response_model=ProfileResponse, summary="获取当前用户画像")
async def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """返回当前用户的显式/隐式画像与标签列表；无画像时返回空结构。"""
    r = await db.execute(
        select(UserProfile).where(UserProfile.user_id == current_user.id)
    )
    profile = r.scalar_one_or_none()
    if not profile:
        return ProfileResponse(
            explicit_profile_json={},
            implicit_profile_json={},
            tags=[],
        )

    # 查该用户所有 tag_edges 并解析 tag 信息
    r2 = await db.execute(
        select(UserTagEdge, UserTag)
        .join(UserTag, UserTagEdge.tag_id == UserTag.id)
        .where(UserTagEdge.user_id == current_user.id)
    )
    tags = [
        TagItem(
            key=tag.key,
            category=tag.category,
            label_zh=tag.label_zh,
            source=edge.source,
            weight=edge.weight,
        )
        for edge, tag in r2.all()
    ]

    return ProfileResponse(
        explicit_profile_json=profile.explicit_profile_json or {},
        implicit_profile_json=profile.implicit_profile_json or {},
        tags=tags,
    )


@router.put("/me/profile", response_model=ProfileResponse, summary="更新当前用户画像")
async def update_my_profile(
    body: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """更新显式画像与/或显式标签边；无画像行则创建。"""
    r = await db.execute(
        select(UserProfile).where(UserProfile.user_id == current_user.id)
    )
    profile = r.scalar_one_or_none()
    if not profile:
        profile = UserProfile(
            user_id=current_user.id,
            explicit_profile_json={},
            implicit_profile_json={},
        )
        db.add(profile)
        await db.flush()

    if body.explicit_profile_json is not None:
        profile.explicit_profile_json = body.explicit_profile_json

    if body.tag_keys is not None:
        # 查 tag_keys 对应的 tag id
        r3 = await db.execute(
            select(UserTag).where(UserTag.key.in_(body.tag_keys))
        )
        key_to_tag = {t.key: t for t in r3.scalars().all()}

        # 删除该用户所有 source=explicit 的边
        await db.execute(
            delete(UserTagEdge).where(
                UserTagEdge.user_id == current_user.id,
                UserTagEdge.source == "explicit",
            )
        )

        # 插入新边（仅使用在字典中存在的 key）
        for key in body.tag_keys:
            tag = key_to_tag.get(key)
            if not tag:
                continue
            edge = UserTagEdge(
                user_id=current_user.id,
                tag_id=tag.id,
                weight=1.0,
                source="explicit",
            )
            db.add(edge)

        # 若本次未传 explicit_profile_json，仅用 tag_keys 合并进现有 explicit
        if body.explicit_profile_json is None and body.tag_keys:
            current = profile.explicit_profile_json or {}
            profile.explicit_profile_json = {**current, "tag_keys": body.tag_keys}

    await db.flush()

    # 返回更新后的 profile（同 GET 结构）
    r2 = await db.execute(
        select(UserTagEdge, UserTag)
        .join(UserTag, UserTagEdge.tag_id == UserTag.id)
        .where(UserTagEdge.user_id == current_user.id)
    )
    tags = [
        TagItem(
            key=tag.key,
            category=tag.category,
            label_zh=tag.label_zh,
            source=edge.source,
            weight=edge.weight,
        )
        for edge, tag in r2.all()
    ]

    return ProfileResponse(
        explicit_profile_json=profile.explicit_profile_json or {},
        implicit_profile_json=profile.implicit_profile_json or {},
        tags=tags,
    )


@router.post("/me/profile/recompute", summary="重新计算隐式画像")
async def recompute_my_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """根据最近 7 天行为日志重算当前用户隐式画像并写回；供定期任务或用户触发。"""
    implicit = await recompute_implicit_profile(db, current_user.id)
    return {"ok": True, "implicit_profile_json": implicit}
