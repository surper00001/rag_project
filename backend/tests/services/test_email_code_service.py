"""邮箱验证码服务测试。"""
import pytest

from app.services import email_code_service


@pytest.mark.asyncio
async def test_send_and_verify_email_code_success(monkeypatch):
    store: dict[str, str] = {}

    async def fake_redis_get(key: str):
        return store.get(key)

    async def fake_redis_set(key: str, value: str, ttl_seconds: int | None = None):
        store[key] = value
        return True

    async def fake_redis_delete(key: str):
        store.pop(key, None)
        return True

    daily_counter: dict[str, int] = {}

    async def fake_redis_incr(key: str, ttl_seconds: int | None = None):
        daily_counter[key] = daily_counter.get(key, 0) + 1
        return daily_counter[key]

    class DummyProvider:
        async def send(self, message):
            assert message.to_email == "u@example.com"

    monkeypatch.setattr(email_code_service, "redis_get", fake_redis_get)
    monkeypatch.setattr(email_code_service, "redis_set", fake_redis_set)
    monkeypatch.setattr(email_code_service, "redis_delete", fake_redis_delete)
    monkeypatch.setattr(email_code_service, "redis_incr", fake_redis_incr)
    monkeypatch.setattr(email_code_service, "get_email_provider", lambda: DummyProvider())
    monkeypatch.setattr(email_code_service, "_generate_code", lambda: "123456")

    await email_code_service.send_email_code("u@example.com", "register")
    ok = await email_code_service.verify_email_code("u@example.com", "register", "123456")
    assert ok is True


@pytest.mark.asyncio
async def test_verify_email_code_invalid(monkeypatch):
    async def fake_redis_get(_key: str):
        return "222222"

    async def fake_redis_delete(_key: str):
        return True

    monkeypatch.setattr(email_code_service, "redis_get", fake_redis_get)
    monkeypatch.setattr(email_code_service, "redis_delete", fake_redis_delete)
    ok = await email_code_service.verify_email_code("u@example.com", "login", "000000")
    assert ok is False

