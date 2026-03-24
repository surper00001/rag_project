"""创建 pgvector 扩展及所有业务表。"""
import uuid

from sqlalchemy import text, select

from app.config import get_settings
from app.core.db.base import Base
from app.core.db.session import engine, async_session_maker
from app.core.security import hash_password
from app.models import (
    Conversation,
    Message,
    KnowledgeBase,
    KnowledgeDocument,
    DocumentChunk,
    User,
    UserLog,
    UserProfile,
    UserTag,
    UserTagEdge,
    Tenant,
    UserTenant,
    HrJobDescription,
    HrRubric,
    HrCandidate,
    HrResume,
    HrEvaluation,
    HrCandidateStatusHistory,
)
from app.core.vector.pgvector_store import EmbeddingVector  # noqa: F401


async def _seed_admin_if_needed() -> None:
    """按环境变量种子初始化首个管理员（可选）。"""
    settings = get_settings()
    username = (settings.admin_seed_username or "").strip()
    password = settings.admin_seed_password or ""
    email = (settings.admin_seed_email or "").strip() or None

    if not username or not password:
        return

    async with async_session_maker() as session:
        r = await session.execute(select(User).where(User.username == username))
        user = r.scalar_one_or_none()
        if user is None:
            user = User(
                id=str(uuid.uuid4()),
                username=username,
                email=email,
                password_hash=hash_password(password),
                is_active=True,
                is_admin=True,
            )
            session.add(user)
        else:
            if not getattr(user, "is_admin", False):
                user.is_admin = True
        await session.commit()


# 内置用户标签（引导页选项）：key 唯一，用于 API 与前端一致
BUILTIN_USER_TAGS: list[tuple[str, str, str, int]] = [
    # 目标 goal
    ("goal_ielts", "goal", "目标：测评/认证", 10),
    ("goal_toefl", "goal", "目标：国际评测", 11),
    ("goal_gaokao", "goal", "目标：学业提升", 12),
    ("goal_cet4", "goal", "目标：阅读理解", 13),
    ("goal_cet6", "goal", "目标：写作表达", 14),
    ("goal_business", "goal", "目标：商务沟通", 15),
    ("goal_interview", "goal", "目标：面试表达", 16),
    ("goal_travel", "goal", "目标：日常交流", 17),
    ("goal_academic", "goal", "目标：学术阅读/论文", 18),
    # 水平 level
    ("level_a1", "level", "水平：入门", 20),
    ("level_a2", "level", "水平：基础", 21),
    ("level_b1", "level", "水平：进阶", 22),
    ("level_b2", "level", "水平：中高级", 23),
    ("level_c1", "level", "水平：高级", 24),
    ("level_vocab_2k", "level", "水平：基础概念", 25),
    ("level_vocab_5k", "level", "水平：扩展概念", 26),
    ("level_vocab_8k", "level", "水平：高阶概念", 27),
    # 薄弱项 weakness
    ("weak_listening", "weakness", "薄弱项：信息接收", 30),
    ("weak_speaking", "weakness", "薄弱项：表达沟通", 31),
    ("weak_reading", "weakness", "薄弱项：阅读理解", 32),
    ("weak_writing", "weakness", "薄弱项：写作输出", 33),
    ("weak_grammar", "weakness", "薄弱项：结构逻辑", 34),
    ("weak_pronunciation", "weakness", "薄弱项：表达准确", 35),
    ("weak_vocabulary", "weakness", "薄弱项：概念掌握", 36),
    # 学习偏好 preference
    ("pref_english_only", "preference", "偏好：术语优先", 40),
    ("pref_mixed", "preference", "偏好：平衡解释", 41),
    ("pref_chinese_main", "preference", "偏好：中文为主", 42),
    ("pref_examples", "preference", "多给例句", 43),
    ("pref_rules", "preference", "讲清规则", 44),
    ("pref_practice", "preference", "多练题", 45),
    # 每日时长 daily_minutes
    ("daily_10", "daily_minutes", "每天约 10 分钟", 50),
    ("daily_20", "daily_minutes", "每天约 20 分钟", 51),
    ("daily_30", "daily_minutes", "每天约 30 分钟", 52),
    ("daily_60", "daily_minutes", "每天 1 小时+", 53),
    # 兴趣领域 interest
    ("interest_tech", "interest", "科技", 60),
    ("interest_business", "interest", "商业", 61),
    ("interest_gaming", "interest", "游戏", 62),
    ("interest_film", "interest", "影视", 63),
    ("interest_sports", "interest", "体育", 64),
    ("interest_medical", "interest", "医学", 65),
    ("interest_law", "interest", "法律", 66),
    ("interest_arts", "interest", "艺术", 67),
]


async def _seed_user_tags_if_needed() -> None:
    """若 user_tags 为空则插入内置标签（可重复执行，按 key 不重复）。"""
    async with async_session_maker() as session:
        r = await session.execute(select(UserTag).limit(1))
        if r.scalar_one_or_none() is not None:
            return
        for key, category, label_zh, sort_order in BUILTIN_USER_TAGS:
            tag = UserTag(key=key, category=category, label_zh=label_zh, sort_order=sort_order)
            session.add(tag)
        await session.commit()


async def init_db() -> None:
    """创建 vector 扩展与表结构；需提前导入所有模型以注册到 Base.metadata。"""
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await _seed_admin_if_needed()
    await _seed_user_tags_if_needed()
