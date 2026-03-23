# RAG Project · 英语学习 AI 项目

基于 RAG + 大模型的**英语学习知识库与 AI 学习网页**脚手架。前端 Next.js、后端 Python FastAPI，支持自有知识库、智能对话与检索增强，为后续接入 3D 单词展示与动画等富媒体学习能力预留扩展空间。

---

## 产品定位与愿景

**当前能力**

- RAG + 知识库 + 对话的通用脚手架
- 用户认证（双 token）、限流、可选人机验证（Cloudflare Turnstile）
- 知识库管理、文档入库、向量检索与 LLM 对话

**产品方向**

将本项目做成**英语学习知识库**与**大模型结合**的 AI 学习网页：用自有英语知识库增强 LLM，提供查词、对话、练习与答疑等学习场景。

**规划中的能力**

- 英语学习知识库：词汇、例句、解析等结构化内容
- 与 LLM 结合的对话 / 练习 / 答疑
- 后续可能：**三维模型展示单词**（3D 场景/模型呈现词汇）、**动画**等富媒体学习体验

---

## 技术架构概览

| 层级 | 技术选型 |
|------|----------|
| **前端** | Next.js 15 (App Router)、TypeScript、Tailwind CSS、shadcn/ui、axios、React Query、Zod、React Hook Form |
| **后端** | FastAPI、PostgreSQL + pgvector、Redis、阿里百炼/OpenAI 兼容 LLM、JWT + 刷新 token、可选 Turnstile |
| **基础设施** | Docker Compose：PostgreSQL（pgvector）、Redis |

---

## 仓库结构

```
├── README.md           # 本文件
├── docker-compose.yml   # PostgreSQL + Redis
├── backend/             # Python FastAPI 后端（API、RAG、知识库、认证）
│   └── README.md        # 后端详细说明
└── web/                 # Next.js 前端（页面、组件、API 封装）
    └── README.md        # 前端详细说明
```

更细的目录约定与 API 说明见各子目录 README。

---

## 快速开始

**环境要求**：WSL2 + Docker（用于 PG + Redis）、Node.js、Python 3.11+

1. **克隆并进入项目根目录**

   ```bash
   git clone https://github.com/surper00001/rag_project.git
   cd rag_project
   ```

2. **启动数据库与 Redis（WSL）**

   ```bash
   # 在 Windows 终端执行即可（通过 wsl 调用）
   wsl -e sh -lc "cd /mnt/d/AI_PROJECT && docker compose up -d"
   ```
   使用当前 [docker-compose.yml](docker-compose.yml)，PostgreSQL 映射端口 `5433`，Redis 端口 `6379`。

3. **执行数据库改表脚本（管理员/审计日志）**

   > 项目未引入 Alembic，启动时只会 `create_all`，不会自动修改已有表结构；所以需要手工执行一次 SQL。

   ```bash
   # 在 WSL 的 Postgres 容器内执行（无需容器挂载宿主目录）
   wsl -e sh -lc "cd /mnt/d/AI_PROJECT && docker compose exec -T postgres psql -U postgres -d ai_platform -f - < backend/scripts/20260318_admin_user_logs.sql"
   ```

4. **后端（uv run，默认端口 3008）**

   ```bash
   cd backend
   cp .env.example .env
   # 编辑 .env：DATABASE_URL=...:5433、REDIS_URL=...:6379、LLM 相关、ADMIN_SEED_* 等
   # 安装依赖（建议使用项目内 .venv）
   .venv\Scripts\python.exe -m pip install -r requirements.txt

   # 启动（推荐使用 uv run；与 Cursor 一键启动保持一致）
   .venv\Scripts\uv.exe run uvicorn app.main:app --host 0.0.0.0 --port 3008
   ```

   Cursor 一键启动方式（无需记命令）：
   - Run & Debug：选择 `Backend: uv run (debug)` 或 `Backend: uv run (no debug)`
   - Tasks：选择 `Backend: uv run (3008)`
5. **前端**

   ```bash
   cd web
   cp .env.example .env.local
   # 编辑 .env.local：NEXT_PUBLIC_API_URL=http://127.0.0.1:3008
   npm install
   npm run dev
   ```

**访问地址**

- 前端：http://localhost:3000  
- 后端 API：http://127.0.0.1:3008  
- API 文档（Scalar）：http://127.0.0.1:3008/docs  
- 健康检查：http://127.0.0.1:3008/health  

---

## 文档与 API

- **后端 API 文档**：启动后端后访问 [Scalar 文档](http://127.0.0.1:3008/docs)；OpenAPI 文件地址：
  - JSON：`GET /api-docs/openapi.json`
  - YAML：`GET /api-docs/openapi.yaml`  
  可用于 Apifox 等工具导入。
- **后端/前端详细说明**：[backend/README.md](backend/README.md)、[web/README.md](web/README.md)。

---

## 管理员与审计日志（user_logs）

本项目支持管理员管理所有用户，并将关键用户行为写入审计日志表 `user_logs`（认证 + 对话 + 知识库 + RAG）。

### 启用管理员（推荐：环境变量种子账号）

在 `backend/.env` 中配置（示例）：

```bash
ADMIN_SEED_USERNAME=admin
ADMIN_SEED_PASSWORD=change-me
ADMIN_SEED_EMAIL=admin@example.com
```

启动后端后会自动：不存在则创建管理员；存在则仅提升为管理员（不覆盖密码）。

### 初始化/改表脚本

- SQL 脚本：`backend/scripts/20260318_admin_user_logs.sql`
- 执行方式见「快速开始」第 3 步。

### 管理员接口（示例）

1) 登录获取 token：`POST /api/v1/auth/login`  
2) 用户列表：`GET /api/v1/admin/users`  
3) 审计日志：`GET /api/v1/admin/user-logs`

最小验证（PowerShell，可直接复制）：

```powershell
# 1) 登录拿 token
$login = Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:3008/api/v1/auth/login" `
  -ContentType "application/json" `
  -Body (@{ username="admin"; password="change-me"; captcha_token="" } | ConvertTo-Json -Compress)

$h = @{ Authorization = "Bearer $($login.access_token)" }

# 2) 用户列表
Invoke-RestMethod -Method Get `
  -Uri "http://127.0.0.1:3008/api/v1/admin/users?page=1&page_size=20" `
  -Headers $h | ConvertTo-Json -Depth 10

# 3) 审计日志
Invoke-RestMethod -Method Get `
  -Uri "http://127.0.0.1:3008/api/v1/admin/user-logs?page=1&page_size=50" `
  -Headers $h | ConvertTo-Json -Depth 10
```

---

## 人机验证（Cloudflare Turnstile）联调说明

后端登录/注册接口支持 Turnstile 人机验证（可选）。联调阶段建议使用 Cloudflare Turnstile **官方 dummy keys**，无需创建 widget 也能把流程跑通；生产环境再替换为正式 key。

- Sitekey（前端用，永远通过）：`1x00000000000000000000AA`
- Secret key（后端用，永远 success）：`1x0000000000000000000000000000000AA`

开启方式（`backend/.env`）：

```bash
TURNSTILE_SITE_KEY=1x00000000000000000000AA
TURNSTILE_SECRET_KEY=1x0000000000000000000000000000000AA
```

说明：
- 当 `TURNSTILE_SECRET_KEY` 为空时：后端会跳过校验（等于不启用验证码）。
- 当使用上述 dummy secret 时：后端会直接放行（即使 `captcha_token` 为空），用于**联调跑通**；生产务必换成正式 secret 并由前端传入真实 `captcha_token`。

---

## 常见问题排查

### 1) 点击 Run/Debug 还是跑 conda

- **重点**：Run & Debug 顶部下拉必须选择我们提供的配置：`Backend: uv run (debug)`。
- **解释器**：检查项目级解释器是否指向 `backend/.venv/Scripts/python.exe`：
  - `.vscode/settings.json`：`python.defaultInterpreterPath`
  - `.vscode/launch.json`：`Backend: uv run (debug)` 的 `python` 与 `program`（应分别指向 `.venv/Scripts/python.exe` 与 `.venv/Scripts/uv.exe`）
### 2) `CREATE EXTENSION vector` 报错

- 说明你连到了 **Windows 服务版 Postgres**（没装 pgvector）。
- 正确姿势：使用 WSL Docker 的 `pgvector/pgvector:pg16`（本仓库 `docker-compose.yml`）。
### 3) 端口占用（3008/5433/6379）

- 后端默认 `3008`；DB `5433`；Redis `6379`。
- 若被占用：先停掉占用进程/容器，或在配置里改端口后同步更新前端 `NEXT_PUBLIC_API_URL`。

Windows 快速查看占用（PowerShell）：

```powershell
Get-NetTCPConnection -State Listen -LocalPort 3008,5433,6379 |
  Select-Object LocalPort,OwningProcess |
  Sort-Object LocalPort
```

### 4) WSL Docker 已启动，但 Windows 连不上 5433/6379

- 先确认容器健康：

```bash
wsl -e sh -lc "cd /mnt/d/AI_PROJECT && docker compose ps"
```

- 再确认端口映射（应看到 `0.0.0.0:5433->5432`、`0.0.0.0:6379->6379`）。若映射异常，重启 compose：

```bash
wsl -e sh -lc "cd /mnt/d/AI_PROJECT && docker compose down && docker compose up -d"
```

---

## 环境变量

根目录无独立环境文件。各端配置请参考：

- 后端：`backend/.env.example`（数据库、Redis、LLM、JWT、Turnstile 等）
- 前端：`web/.env.example` 或 `web/.env.local`（`NEXT_PUBLIC_API_URL`）

---

## 路线图（简要）

1. **英语知识库**：导入词汇、例句、解析，构建可检索的学习资料库  
2. **学习场景**：对话练习、查词答疑、错题与复习  
3. **富媒体扩展**：3D 单词展示、动画与交互，提升学习体验  

---

## License

待定。
