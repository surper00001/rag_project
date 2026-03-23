"""用户画像 API 的请求/响应模型。"""
from pydantic import BaseModel, Field


class TagItem(BaseModel):
    """用户已选标签项（含标签信息）。"""
    key: str = Field(..., description="标签 key")
    category: str = Field(..., description="分类：goal/level/weakness/preference/interest/daily_minutes")
    label_zh: str = Field(..., description="中文展示名")
    source: str = Field(..., description="来源：explicit | implicit")
    weight: float = Field(1.0, description="权重")


class ProfileResponse(BaseModel):
    """GET /me/profile 响应：显式/隐式画像与标签列表。"""
    explicit_profile_json: dict = Field(default_factory=dict, description="显式画像（引导页/设置页填写）")
    implicit_profile_json: dict = Field(default_factory=dict, description="隐式画像（系统推断，可开关）")
    tags: list[TagItem] = Field(default_factory=list, description="用户标签列表（含 label）")


class UpdateProfileRequest(BaseModel):
    """PUT /me/profile 请求：更新显式画像与标签。"""
    explicit_profile_json: dict | None = Field(None, description="显式画像 JSON，不传则不覆盖")
    tag_keys: list[str] | None = Field(None, description="显式选择的标签 key 列表，不传则不更新边")
