"""腾讯云 SES provider 测试。"""
import pytest

from app.services.email.providers.base import EmailMessage
from app.services.email.providers.tencent_ses_provider import TencentSESProvider


class _DummyResponse:
    def __init__(self, data: dict):
        self._data = data

    def raise_for_status(self):
        return None

    def json(self):
        return self._data


class _DummyClient:
    def __init__(self, response_data: dict):
        self._response_data = response_data
        self.last_headers = None
        self.last_content = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return None

    async def post(self, _url: str, content: bytes, headers: dict):
        self.last_content = content
        self.last_headers = headers
        return _DummyResponse(self._response_data)


@pytest.mark.asyncio
async def test_tencent_ses_send_success(monkeypatch):
    from app.services.email.providers import tencent_ses_provider as mod

    class _Settings:
        tencent_ses_secret_id = "sid"
        tencent_ses_secret_key = "skey"
        tencent_ses_region = "ap-guangzhou"
        tencent_ses_from_email_address = "noreply@example.com"
        tencent_ses_template_id = 0

    dummy_client = _DummyClient({"Response": {"RequestId": "ok"}})

    monkeypatch.setattr(mod, "get_settings", lambda: _Settings())
    monkeypatch.setattr(mod.httpx, "AsyncClient", lambda timeout=10.0: dummy_client)

    provider = TencentSESProvider()
    await provider.send(EmailMessage(to_email="u@example.com", subject="验证码", text_body="123456"))

    assert "Authorization" in dummy_client.last_headers
    assert dummy_client.last_headers["X-TC-Action"] == "SendEmail"
    assert b"u@example.com" in dummy_client.last_content


@pytest.mark.asyncio
async def test_tencent_ses_send_error(monkeypatch):
    from app.services.email.providers import tencent_ses_provider as mod

    class _Settings:
        tencent_ses_secret_id = "sid"
        tencent_ses_secret_key = "skey"
        tencent_ses_region = "ap-guangzhou"
        tencent_ses_from_email_address = "noreply@example.com"
        tencent_ses_template_id = 0

    dummy_client = _DummyClient(
        {"Response": {"Error": {"Code": "InvalidParameter", "Message": "bad request"}}}
    )

    monkeypatch.setattr(mod, "get_settings", lambda: _Settings())
    monkeypatch.setattr(mod.httpx, "AsyncClient", lambda timeout=10.0: dummy_client)

    provider = TencentSESProvider()
    with pytest.raises(RuntimeError, match="Tencent SES send failed"):
        await provider.send(EmailMessage(to_email="u@example.com", subject="验证码", text_body="123456"))

