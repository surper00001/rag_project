"""
HR / 多租户业务错误码常量（机器可识别）。

对应 docs/03-backend-api-and-tasks.md「错误码规范」；异步任务失败时写入 Redis 的 error_code 字段应使用下列取值。
HTTP 层对跨租户等资源问题统一使用 403，避免泄露资源是否存在（见 docs/01 错误码策略）。
"""

JSON_SCHEMA_VIOLATION = "JSON_SCHEMA_VIOLATION"
EVIDENCE_GATE_FAILURE = "EVIDENCE_GATE_FAILURE"
TENANT_FORBIDDEN = "TENANT_FORBIDDEN"
DOCUMENT_PARSE_FAILED = "DOCUMENT_PARSE_FAILED"
