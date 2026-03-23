# AI Project — Backend (Python)

FastAPI backend: RAG, pgvector, PostgreSQL (business data), knowledge base, chat history, and context handling. Built for **maintainability**, **extensibility**, and **readability**.

## Stack

- **FastAPI** — API layer
- **PostgreSQL** — business data (conversations, messages, knowledge base metadata)
- **pgvector** — vector store (same DB)
- **SQLAlchemy 2 (async)** — ORM, session, migrations
- **OpenAI** — embeddings and chat (OpenAI-compatible APIs, e.g. DashScope)
- **LangChain** — RAG chain (prompt + retriever + LLM), streaming, optional observability
- **pydantic-settings** — config from env

## Quick start

1. **PostgreSQL with pgvector**

   Create a DB and enable the extension:

   ```bash
   createdb ai_project
   psql ai_project -c "CREATE EXTENSION IF NOT EXISTS vector;"
   ```

2. **Env**

   ```bash
   cp .env.example .env
   # Set OPENAI_API_KEY and DATABASE_URL
   ```

3. **使用 uv（推荐，安装到 D 盘）**

   安装 uv 并将工作目录放到 D 盘（在安装前或系统/用户环境变量中设置）：

   - `UV_HOME=D:\uv`（uv 的缓存与数据目录）
   - 可选：`UV_CACHE_DIR=D:\uv\cache`

   安装 uv（任选其一）：

   ```bash
   # Windows (PowerShell)
   irm https://astral.sh/uv/install.ps1 | iex

   # 或 pip 安装（需先有 Python）
   pip install uv
   ```

   创建虚拟环境并安装依赖（项目在 D 盘时，.venv 即在 D 盘）：

   ```bash
   cd backend
   uv venv
   # Windows 激活:  .venv\Scripts\activate
   # Unix 激活:     source .venv/bin/activate
   uv pip install -r requirements.txt
   ```

4. **启动**

   ```bash
   # 激活上述 .venv 后
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

   或使用 uv 直接运行（无需先 activate）：

   ```bash
   uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

   API: http://localhost:8000  
   Docs: http://localhost:8000/docs

   依赖变更后更新：`uv pip install -r requirements.txt`

## Project layout

```
app/
  main.py           # FastAPI app, CORS, error format, routes
  config.py         # Settings from env (single source)
  api/
    deps.py         # get_db
    v1/
      chat.py       # POST /api/v1/chat
      rag.py       # POST /api/v1/rag/query
      knowledge.py  # POST/GET /api/v1/knowledge, POST /api/v1/knowledge/ingest
  services/
    chat.py         # Context + RAG + LLM, persist
    rag.py          # Retrieval
    knowledge_base.py # Ingest: chunk -> embed -> vector + PG
    context.py      # Load history from PG
  core/
    db/             # AsyncSession, engine, init_db (pgvector + tables)
    vector/         # VectorStore interface, PgVectorStore
    rag/            # Chunking, retrieval, rerank, types
    embedding.py    # OpenAI embeddings
    llm.py          # OpenAI chat + LangChain ChatOpenAI
    llm_chain.py    # RAG chain (invoke / stream)
    prompts.py      # Prompt templates (configurable)
  agents/           # Placeholder tools for future Agent/Tools
  models/           # Conversation, Message, KnowledgeBase, KnowledgeDocument, DocumentChunk
  schemas/          # Pydantic (aligned with frontend)
```

## API (v1)

- **POST /api/v1/chat** — Chat (messages, optional conversation_id). Uses history + RAG (LangChain) + LLM, writes to PG.
- **POST /api/v1/chat/stream** — Streaming chat via SSE; same auth/rate limit as `/chat`.
- **POST /api/v1/rag/query** — RAG only: query, top_k, optional knowledge_base_id.
- **POST /api/v1/knowledge** — Create knowledge base.
- **GET /api/v1/knowledge** — List knowledge bases.
- **POST /api/v1/knowledge/ingest** — Ingest document (text) into a knowledge base.
- **GET /api/v1/admin/users** — Admin: list users.
- **PATCH /api/v1/admin/users/{user_id}** — Admin: update user (`is_active`, `is_admin`).
- **GET /api/v1/admin/user-logs** — Admin: query audit logs.

Error responses use `{ "code", "message", "details" }` to match the frontend.

### Optional config (env)

- **Prompts**: `SYSTEM_PROMPT_TEMPLATE`, `RAG_SYSTEM_PROMPT_TEMPLATE` — override default prompts (use `{context}` in RAG template).
- **RAG rerank**: `RERANK_ENABLED`, `RERANK_TOP_K`, `RERANK_MODEL_OR_URL` — enable reranking after vector search (placeholder; wire your reranker in `app/core/rag/rerank.py`).
- **LangSmith**: `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT` — enable tracing for LangChain calls.
- **Admin seed（可选）**：设置后启动时自动创建/提升一个管理员账号（不覆盖已有密码）：
  - `ADMIN_SEED_USERNAME`
  - `ADMIN_SEED_PASSWORD`
  - `ADMIN_SEED_EMAIL`（可选）

## 数据库表结构变更（手工 SQL）

目前项目启动时会调用 `init_db()` 执行 `create_all` 创建缺失的表，但**不会自动修改已存在表结构**（未引入 Alembic）。

```bash
# 执行管理员 + 审计日志的改表脚本（可重复执行）
psql "postgresql://postgres:postgres@localhost:5432/ai_project" -f backend/scripts/20260318_admin_user_logs.sql
```

## 管理员与审计日志：快速验证

1) 在 `.env` 中配置种子管理员（示例）：

```bash
ADMIN_SEED_USERNAME=admin
ADMIN_SEED_PASSWORD=change-me
```

2) 启动服务后，先登录获取 token：

```bash
curl -s -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"admin\",\"password\":\"change-me\"}"
```

3) 使用 access_token 调用管理员接口：

```bash
# 用户列表
curl -s "http://localhost:8000/api/v1/admin/users?page=1&page_size=20" \
  -H "Authorization: Bearer <access_token>"

# 审计日志
curl -s "http://localhost:8000/api/v1/admin/user-logs?page=1&page_size=50" \
  -H "Authorization: Bearer <access_token>"
```
