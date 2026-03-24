"""腾讯云 SES API provider（v20201002）。"""
from __future__ import annotations

import hashlib
import hmac
import json
from datetime import datetime, timezone

import httpx

from app.config import get_settings
from app.services.email.providers.base import EmailMessage

_TC3_ALGORITHM = "TC3-HMAC-SHA256"
_TC3_SERVICE = "ses"
_TC3_VERSION = "2020-10-02"
_TC3_ACTION = "SendEmail"
_TC3_HOST = "ses.tencentcloudapi.com"
_TC3_ENDPOINT = f"https://{_TC3_HOST}"
_TC3_CONTENT_TYPE = "application/json; charset=utf-8"


def _sha256_hex(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _hmac_sha256(key: bytes, data: str) -> bytes:
    return hmac.new(key, data.encode("utf-8"), hashlib.sha256).digest()


def _build_authorization(
    *,
    secret_id: str,
    secret_key: str,
    payload: str,
    timestamp: int,
    date_utc: str,
) -> str:
    canonical_headers = (
        f"content-type:{_TC3_CONTENT_TYPE}\n"
        f"host:{_TC3_HOST}\n"
        f"x-tc-action:{_TC3_ACTION.lower()}\n"
    )
    signed_headers = "content-type;host;x-tc-action"
    canonical_request = "\n".join(
        [
            "POST",
            "/",
            "",
            canonical_headers,
            signed_headers,
            _sha256_hex(payload),
        ]
    )

    credential_scope = f"{date_utc}/{_TC3_SERVICE}/tc3_request"
    string_to_sign = "\n".join(
        [
            _TC3_ALGORITHM,
            str(timestamp),
            credential_scope,
            _sha256_hex(canonical_request),
        ]
    )

    secret_date = _hmac_sha256(("TC3" + secret_key).encode("utf-8"), date_utc)
    secret_service = hmac.new(secret_date, _TC3_SERVICE.encode("utf-8"), hashlib.sha256).digest()
    secret_signing = hmac.new(secret_service, b"tc3_request", hashlib.sha256).digest()
    signature = hmac.new(secret_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    return (
        f"{_TC3_ALGORITHM} Credential={secret_id}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )


class TencentSESProvider:
    async def send(self, message: EmailMessage) -> None:
        settings = get_settings()
        if not settings.tencent_ses_secret_id or not settings.tencent_ses_secret_key:
            raise RuntimeError("Tencent SES credentials are not configured")
        if not settings.tencent_ses_from_email_address:
            raise RuntimeError("Tencent SES from email address is not configured")

        payload_obj = {
            "FromEmailAddress": settings.tencent_ses_from_email_address,
            "Destination": [message.to_email],
            "Subject": message.subject,
            "Content": {
                "Simple": {
                    "Text": message.text_body,
                    "Html": "",
                }
            },
        }
        if settings.tencent_ses_template_id:
            payload_obj["Template"] = {
                "TemplateID": int(settings.tencent_ses_template_id),
                "TemplateData": "{}",
            }
        payload = json.dumps(payload_obj, ensure_ascii=False, separators=(",", ":"))

        now = datetime.now(timezone.utc)
        timestamp = int(now.timestamp())
        date_utc = now.strftime("%Y-%m-%d")
        authorization = _build_authorization(
            secret_id=settings.tencent_ses_secret_id,
            secret_key=settings.tencent_ses_secret_key,
            payload=payload,
            timestamp=timestamp,
            date_utc=date_utc,
        )

        headers = {
            "Authorization": authorization,
            "Content-Type": _TC3_CONTENT_TYPE,
            "Host": _TC3_HOST,
            "X-TC-Action": _TC3_ACTION,
            "X-TC-Version": _TC3_VERSION,
            "X-TC-Region": settings.tencent_ses_region,
            "X-TC-Timestamp": str(timestamp),
        }
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(_TC3_ENDPOINT, content=payload.encode("utf-8"), headers=headers)
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPError as exc:
            raise RuntimeError(f"Tencent SES request failed: {exc}") from exc

        error_info = data.get("Response", {}).get("Error")
        if error_info:
            code = error_info.get("Code", "UnknownError")
            message_text = error_info.get("Message", "Unknown Tencent SES error")
            raise RuntimeError(f"Tencent SES send failed: {code} - {message_text}")

