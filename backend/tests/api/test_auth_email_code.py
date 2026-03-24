"""认证邮箱验证码 API 契约测试（无需真实数据库）。"""
from app.main import app


def test_auth_email_code_routes_registered():
    paths = {getattr(route, "path", "") for route in app.routes}
    assert "/api/v1/auth/email-code/send" in paths
    assert "/api/v1/auth/login/email-code" in paths


def test_register_requires_email_and_email_code_in_openapi():
    schema = app.openapi()
    register_request = (
        schema["components"]["schemas"]["RegisterRequest"]["required"]
    )
    assert "email" in register_request
    assert "email_code" in register_request

