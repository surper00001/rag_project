# 后端 API 设计（hr/*）与异步任务协议

## 端点总览（v1/MVP 重点）
- 知识库（复用已有）
  - `POST /api/v1/knowledge`
  - `POST /api/v1/knowledge/ingest/upload`
  - `GET /api/v1/knowledge`
- JD 生成
  - `POST /api/v1/hr/job-descriptions/generate`（异步：返回 task_id）
- Rubric 管理
  - `POST /api/v1/hr/rubrics`
  - `GET /api/v1/hr/rubrics`
  - `PATCH /api/v1/hr/rubrics/{rubric_id}`
- 候选人
  - `POST /api/v1/hr/candidates`
  - `GET /api/v1/hr/candidates`
  - `GET /api/v1/hr/candidates/{candidate_id}`
- 简历评估（核心）
  - `POST /api/v1/hr/candidates/{candidate_id}/evaluations`（异步）
  - `GET /api/v1/hr/candidates/{candidate_id}/evaluations`
- 状态流转
  - `POST /api/v1/hr/candidates/{candidate_id}/status`

## HR 任务协议（统一复用知识库入库任务的体验）

### 任务状态
- `pending`：排队中
- `running`：解析/检索/生成中（progress 可随阶段变化）
- `done`：结果落库完成
- `failed`：失败，返回可读错误与可修复建议

### 任务轮询端点（建议）
- `GET /api/v1/hr/tasks/{task_id}`

### 任务 payload 规范（设计层约定）
- 成功（done）：
  - `task_id`
  - `status=done`
  - `message`
  - `progress=100`
  - 业务对象 id：例如 `job_description_id` 或 `evaluation_id`
  - 可选 `result_preview`：用于前端立即展示卡片（避免多一次 GET）
- 失败（failed）：
  - `task_id`
  - `status=failed`
  - `message`（面向 HR 的可读错误摘要）
  - `error_code`（机器可识别，如 `JSON_SCHEMA_VIOLATION`）
  - `repair_hint`（建议：换 rubric / 增加 standards KB / 使用更严格模式重试）

## 端点职责边界（为聊天页 Tool-Chat 服务）
- 聊天页不直接做“随意聊天”，而是把 intent 路由到上述端点。
- 每个端点都必须：
  - 强制 tenant 校验
  - 强制输出结构化 JSON（JD/evaluation）
  - 失败时返回可修复 error_code + repair_hint

---

## 时序图：JD 生成（体现 Small-to-Big + Hybrid + Rerank）
```mermaid
sequenceDiagram
  participant HR as HR前端
  participant API as JD生成API
  participant Task as HR任务worker
  participant Orchestrator as RAG编排器
  participant Parser as document/输入整理（可选）
  participant Retriever as Hybrid+Rerank Retrievers
  participant LLM as LLM JD链
  participant DB as DB落库

  HR->>API: POST /hr/job-descriptions/generate（异步）
  API-->>HR: 202 { task_id }
  API->>Task: run(task_id, job_input, knowledge_base_ids)

  Task->>Orchestrator: orchestrate(Small-to-Big + Hybrid + Rerank)
  Orchestrator->>Retriever: StageA Hybrid检索（小上下文）
  Retriever-->>Orchestrator: top evidence chunks
  Orchestrator->>LLM: JSON outline Draft
  Orchestrator->>Retriever: StageB 扩展检索（缺口补齐）
  Orchestrator->>LLM: JSON final dj_json
  LLM-->>Orchestrator: dj_json
  Orchestrator->>DB: 保存 hr_job_descriptions（version）
  DB-->>Task: ok
  Task-->>API: task done（task_id -> job_description_id）
  API-->>HR: GET /hr/tasks/{task_id} done
```

---

## 时序图：简历初筛评估（体现 Hybrid + Rerank + Small-to-Big + Evidence Gating）
```mermaid
sequenceDiagram
  participant HR as HR前端
  participant API as ResumeEvalAPI
  participant Task as HR任务worker
  participant Parser as document_parser
  participant Orchestrator as RAG编排器
  participant Retriever as Hybrid检索器
  participant Reranker as 精排器
  participant LLM as LLM评分链
  participant DB as DB落库

  HR->>API: POST /hr/candidates/{id}/evaluations（异步）
  API-->>HR: 202 { task_id }
  API->>Task: run(task_id, resume_file, rubric_id, standards_kb_ids)

  Task->>Parser: parse_file_to_text(resume_file)
  Parser-->>Task: resume_text

  Task->>Orchestrator: pipeline(Hybrid + Rerank + Small-to-Big)
  Orchestrator->>Retriever: Hybrid（keyword+vector）定位 criteria 口径与否决项定义（Stage1）
  Retriever-->>Orchestrator: initial evidence candidates
  Orchestrator->>Reranker: rerank evidence
  Reranker-->>Orchestrator: top reranked evidence

  Orchestrator->>LLM: Small-to-Big StageA（证据门控 draft）
  LLM-->>Orchestrator: criteria_scores draft + evidence_quotes + gaps
  Orchestrator->>Retriever: StageB 扩展检索（按 gaps 扩展）
  Orchestrator->>LLM: Small-to-Big StageB + Final JSON（evidence_quotes 不足只能标低置信/缺口补问）
  LLM-->>Orchestrator: evaluation_json
  Orchestrator->>DB: 保存 hr_evaluations（evaluation_json + overall_score）
  DB-->>Task: ok
  Task-->>API: task done（task_id -> evaluation_id）
  API-->>HR: GET task done（返回结构化卡片）
```

## 状态流转端点设计（同步）
```mermaid
sequenceDiagram
  participant HR as HR前端
  participant API as CandidateStatusAPI
  participant DB as StatusHistory落库

  HR->>API: POST /hr/candidates/{id}/status {to_status, note}
  API->>DB: 写 hr_candidate_status_history（tenant 校验）
  DB-->>API: ok
  API-->>HR: { ok: true }
```

---

## 错误码规范（设计层建议）
- `JSON_SCHEMA_VIOLATION`：LLM 输出不符合 schema
- `EVIDENCE_GATE_FAILURE`：证据不足导致无法生成高置信评分（可用 repair_hint 引导 rerun）
- `TENANT_FORBIDDEN`：资源不属于当前 tenant
- `DOCUMENT_PARSE_FAILED`：简历解析失败（pdf 无文字层等）

