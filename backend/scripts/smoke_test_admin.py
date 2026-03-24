import json
import sys
import urllib.request

BASE = "http://127.0.0.1:8000"


def req(method: str, path: str, body=None, headers=None, timeout: int = 20):
    url = BASE + path
    data = None
    h = {"Accept": "application/json"}
    if headers:
        h.update(headers)
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        h["Content-Type"] = "application/json"
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return resp.status, raw


def main() -> int:
    # 1) health
    s, raw = req("GET", "/health")
    print("health_status:", s)
    print("health_body:", raw)

    # 2) login seeded admin
    s, raw = req(
        "POST",
        "/api/v1/auth/login",
        {"username": "admin", "password": "change-me", "captcha_token": ""},
    )
    print("login_status:", s)
    print("login_body:", raw)
    if s != 200:
        return 1
    access = json.loads(raw)["access_token"]
    auth = {"Authorization": f"Bearer {access}"}

    # 3) admin users（取 admin 用户 id，用于加入租户）
    s, raw = req("GET", "/api/v1/admin/users?page=1&page_size=20", headers=auth)
    print("admin_users_status:", s)
    print("admin_users_body:", raw[:800])
    if s != 200:
        return 1
    users = json.loads(raw).get("items") or []
    user_id = next((u["id"] for u in users if u.get("username") == "admin"), None)
    if not user_id and users:
        user_id = users[0]["id"]
    if not user_id:
        print("no user id for tenant bind")
        return 1

    # 3b) 创建租户并将当前用户加入（知识库接口需要 X-Tenant-Id）
    s, raw = req(
        "POST",
        "/api/v1/admin/tenants",
        {"name": "Smoke Tenant"},
        headers=auth,
    )
    print("admin_create_tenant_status:", s)
    print("admin_create_tenant_body:", raw[:400])
    if s != 200:
        return 1
    tenant_id = json.loads(raw)["id"]
    s, raw = req(
        "POST",
        f"/api/v1/admin/tenants/{tenant_id}/users/{user_id}",
        headers=auth,
    )
    print("admin_bind_tenant_status:", s)
    print("admin_bind_tenant_body:", raw[:400])
    if s != 200:
        return 1
    tenant_headers = {**auth, "X-Tenant-Id": tenant_id}

    # 4) knowledge list（多租户下须带 X-Tenant-Id）
    s, raw = req("GET", "/api/v1/knowledge", headers=tenant_headers)
    print("knowledge_list_status:", s)
    print("knowledge_list_body:", raw[:800])

    # 5) rag query (may be empty depending on KB/vector state)
    try:
        s, raw = req(
            "POST",
            "/api/v1/rag/query",
            {"query": "test", "top_k": 1, "knowledge_base_id": None},
            headers=auth,
            timeout=30,
        )
        print("rag_query_status:", s)
        print("rag_query_body:", raw[:800])
    except Exception as e:
        print("rag_query_error:", str(e))

    # 6) admin user logs
    s, raw = req("GET", "/api/v1/admin/user-logs?page=1&page_size=50", headers=auth)
    print("admin_user_logs_status:", s)
    print("admin_user_logs_body:", raw[:800])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

