"""认证相关请求/响应模型：登录、注册、刷新、登出、令牌。"""
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """登录请求"""

    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")
    captcha_token: str = Field("", description="人机验证 token（Turnstile），未配置时可为空")


class RegisterRequest(BaseModel):
    """注册请求"""

    username: str = Field(..., min_length=2, max_length=128, description="用户名，2～128 字符")
    password: str = Field(..., min_length=6, description="密码，至少 6 位")
    email: str | None = Field(None, description="邮箱，可选")
    captcha_token: str = Field("", description="人机验证 token（Turnstile），未配置时可为空")


class TokenResponse(BaseModel):
    """令牌响应"""

    access_token: str = Field(..., description="访问令牌，请求头 Authorization: Bearer <token>")
    refresh_token: str = Field(..., description="刷新令牌，用于换取新的 access_token")
    expires_in: int = Field(..., description="access_token 有效时长，单位秒")
    token_type: str = Field("bearer", description="令牌类型，固定为 bearer")


class RefreshRequest(BaseModel):
    """刷新令牌请求"""

    refresh_token: str = Field(..., description="当前有效的 refresh_token")


class LogoutRequest(BaseModel):
    """登出请求"""

    refresh_token: str = Field("", description="要失效的 refresh_token，可选")
