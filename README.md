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

**环境要求**：Docker（用于 PG + Redis）、Node.js、Python 3.11+

1. **克隆并进入项目根目录**

   ```bash
   git clone https://github.com/surper00001/rag_project.git
   cd rag_project
   ```

2. **启动数据库与 Redis**

   ```bash
   docker-compose up -d
   ```
   使用当前 [docker-compose.yml](docker-compose.yml)，PostgreSQL 映射端口 5433，Redis 端口 6379。

3. **后端**

   ```bash
   cd backend
   cp .env.example .env
   # 编辑 .env：DATABASE_URL、REDIS_URL、LLM 相关等
   pip install -r requirements.txt
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8002
   ```

4. **前端**

   ```bash
   cd web
   cp .env.example .env.local
   # 编辑 .env.local：NEXT_PUBLIC_API_URL=http://127.0.0.1:8002
   npm install
   npm run dev
   ```

**访问地址**

- 前端：http://localhost:3000  
- 后端 API：http://127.0.0.1:8002  
- API 文档（Scalar）：http://127.0.0.1:8002/docs  
- 健康检查：http://127.0.0.1:8002/health  

---

## 文档与 API

- **后端 API 文档**：启动后端后访问 [Scalar 文档](http://127.0.0.1:8002/docs)；OpenAPI 文件地址：
  - JSON：`GET /api-docs/openapi.json`
  - YAML：`GET /api-docs/openapi.yaml`  
  可用于 Apifox 等工具导入。
- **后端/前端详细说明**：[backend/README.md](backend/README.md)、[web/README.md](web/README.md)。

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
