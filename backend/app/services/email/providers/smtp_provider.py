"""SMTP 邮件发送 provider。"""
from __future__ import annotations

import smtplib
from email.message import EmailMessage as MimeEmailMessage

from app.config import get_settings
from app.services.email.providers.base import EmailMessage


class SMTPProvider:
    async def send(self, message: EmailMessage) -> None:
        from anyio import to_thread

        await to_thread.run_sync(self._send_sync, message)

    def _send_sync(self, message: EmailMessage) -> None:
        settings = get_settings()
        if not settings.smtp_host:
            raise RuntimeError("SMTP host is not configured")

        mime_message = MimeEmailMessage()
        mime_message["From"] = settings.email_from
        mime_message["To"] = message.to_email
        mime_message["Subject"] = message.subject
        mime_message.set_content(message.text_body)

        if settings.smtp_use_ssl:
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=10) as client:
                if settings.smtp_user:
                    client.login(settings.smtp_user, settings.smtp_password)
                client.send_message(mime_message)
            return

        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as client:
            client.starttls()
            if settings.smtp_user:
                client.login(settings.smtp_user, settings.smtp_password)
            client.send_message(mime_message)

