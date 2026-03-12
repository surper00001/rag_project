# AI Project — Backend (Python)

FastAPI backend: RAG, pgvector, PostgreSQL (business data), knowledge base, chat history, and context handling. Built for **maintainability**, **extensibility**, and **readability**.

## Stack

- **FastAPI** — API layer
- **PostgreSQL** — business data (conversations, messages, knowledge base metadata)
- **pgvector** — vector store (same DB)
- **SQLAlchemy 2 (async)** — ORM, session, migrations
- **OpenAI** — embeddings and chat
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

3. **Conda 环境与依赖（推荐）**

   ```bash
   cd backend
   conda env create -f environment.yml
   conda activate ai-project-backend
   ```

   或使用 pip/venv：

   ```bash
   python -m venv venv
   # Windows: venv\Scripts\activate
   # Unix: source venv/bin/activate
   pip install -r requirements.txt
   ```

4. **启动**

   ```bash
   conda activate ai-project-backend   # 若用 conda
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

   API: http://localhost:8000  
   Docs: http://localhost:8000/docs

   更新 conda 环境（依赖变更后）：`conda env update -f environment.yml --prune`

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
    rag/            # Chunking, retrieval, types
    embedding.py    # OpenAI embeddings
    llm.py          # OpenAI chat
  models/           # Conversation, Message, KnowledgeBase, KnowledgeDocument, DocumentChunk
  schemas/          # Pydantic (aligned with frontend)
```

## API (v1)

- **POST /api/v1/chat** — Chat (messages, optional conversation_id). Uses history + RAG + LLM, writes to PG.
- **POST /api/v1/rag/query** — RAG only: query, top_k, optional knowledge_base_id.
- **POST /api/v1/knowledge** — Create knowledge base.
- **GET /api/v1/knowledge** — List knowledge bases.
- **POST /api/v1/knowledge/ingest** — Ingest document (text) into a knowledge base.

Error responses use `{ "code", "message", "details" }` to match the frontend.

## Migrations

Tables can be created on startup via `init_db()`. For production, use Alembic:

```bash
alembic init alembic
# Point alembic to app.core.db.base and app.models / embedding_vectors
alembic revision --autogenerate -m "initial"
alembic upgrade head
```
