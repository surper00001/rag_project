"""HR 与租户相关路由的轻量测试（不依赖真实 PostgreSQL 时仍可跑部分用例）。"""
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


def test_hr_routes_registered():
    paths = [getattr(r, "path", "") for r in app.routes]
    assert any(p.endswith("/hr/tasks/{task_id}") or "/hr/tasks/" in p for p in paths)


@pytest.mark.asyncio
async def test_hr_task_requires_auth():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        r = await client.get(
            "/api/v1/hr/tasks/00000000-0000-4000-8000-000000000001",
            headers={"X-Tenant-Id": "00000000-0000-4000-8000-000000000002"},
        )
        assert r.status_code == 401


@pytest.mark.asyncio
async def test_knowledge_list_requires_auth_and_tenant():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        r = await client.get("/api/v1/knowledge")
        assert r.status_code == 401
