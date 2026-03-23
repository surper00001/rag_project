"""认证相关请求/响应模型：登录、注册、刷新、登出、令牌。"""
from pydantic import BaseModel, Field, EmailStr

USERNAME_PATTERN = r"^[A-Za-z0-9_\u4e00-\u9fff]{2,32}$"
USERNAME_RULE_HINT = "用户名仅允许中文/英文/数字/下划线，长度 2～32"


class LoginRequest(BaseModel):
    """登录请求"""

    username: str = Field(
        ...,
        min_length=2,
        max_length=32,
        pattern=USERNAME_PATTERN,
        description=USERNAME_RULE_HINT,
    )
    # bcrypt 明文密码有效长度上限为 72 bytes（超过会被截断或直接报错），这里直接限制避免 500
    password: str = Field(..., min_length=6, max_length=72, description="密码，6～72 位")
    captcha_token: str = Field("", description="人机验证 token（Turnstile），未配置时可为空")


class RegisterRequest(BaseModel):
    """注册请求"""

    username: str = Field(
        ...,
        min_length=2,
        max_length=32,
        pattern=USERNAME_PATTERN,
        description=USERNAME_RULE_HINT,
    )
    # bcrypt 明文密码有效长度上限为 72 bytes（超过会被截断或直接报错），这里直接限制避免 500
    password: str = Field(..., min_length=6, max_length=72, description="密码，6～72 位")
    email: EmailStr | None = Field(None, description="邮箱，可选（若填写需为合法邮箱）")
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
