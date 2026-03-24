"""邮件 provider 工厂。"""
from __future__ import annotations

from app.config import get_settings
from app.services.email.providers.base import EmailProvider
from app.services.email.providers.smtp_provider import SMTPProvider
from app.services.email.providers.tencent_ses_provider import TencentSESProvider


class _AliyunDirectMailProvider:
    async def send(self, message):  # pragma: no cover - 阶段2实现
        raise NotImplementedError("Aliyun DirectMail provider is not implemented yet")


def get_email_provider() -> EmailProvider:
    settings = get_settings()
    provider = settings.email_provider.strip().lower()
    if provider == "smtp":
        return SMTPProvider()
    if provider == "aliyun_dm":
        return _AliyunDirectMailProvider()
    if provider == "tencent_ses":
        return TencentSESProvider()
    raise ValueError(f"Unsupported email provider: {settings.email_provider}")

