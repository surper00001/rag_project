"""邮件发送 provider 抽象层。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(slots=True)
class EmailMessage:
    to_email: str
    subject: str
    text_body: str


class EmailProvider(Protocol):
    async def send(self, message: EmailMessage) -> None:
        """发送邮件；失败时抛异常。"""

