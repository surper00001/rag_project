# HR 智能系统（v1）前后端功能与交互设计（含 Small-to-Big / Hybrid / Rerank + Prompt 策略）

> 目标：基于你现有工程的「知识库入库（RAG 上下文）」+「RAG 检索」+「LLM 生成/流式对话」+「用户鉴权与审计日志」，实现一个给 HR 使用的招聘 AI 工作台：自动生成 DJ（岗位描述）、配置 Rubric（评分体系）、上传简历进行初筛打分，并对候选人进行状态流转与复核。

---

## 1. 设计思考步骤（先定边界，再定交互）

1. **先复用你的能力边界**：你的后端已有 `knowledge` 入库（支持异步）、已有 `rag/query` 检索、已有 RAG 链路可把“上下文拼进 Prompt”。这意味着“所有需要用标准文档裁判”的环节，必须显式走知识库检索，而不是复用当前 `/api/v1/chat`。
2. **再把 HR 业务对象固化**：JD（岗位描述）、Rubric（评分口径）、Candidate（候选人）、Resume（简历文本）、Evaluation（评估结果）、StatusHistory（状态历史）必须有清晰数据结构，才能保证 HR 可复核、可追溯。
3. **让 RAG 三种策略都体现在关键路径**：把三种 RAG 作为可配置的“检索编排器”（不是仅凭空描述），并分别落到 JD 生成、简历评估、Rubric/口径提取等不同端点。
4. **让 Prompt 策略多样且可控**：至少包含“结构化 JSON 强约束 + 多轮校验（draft-critique-revise）+ 证据摘录/引用 + Rubric 对齐与分数规则化”，用于降低 LLM 幻觉与不可解析输出风险。
5. **最后才是前端交互**：HR 的体验关键在于“为什么这么打分/这么生成”，所以 UI 必须把：证据、引用片段、版本、阈值结论显式展示；并为长任务提供进度与重试。

---

## 2. 角色与权限（HR 为主，管理员为辅）

### 2.1 角色
- **HR 用户**：创建/管理知识库、生成 JD、配置 Rubric、上传简历评估、维护候选人状态。
- **管理员**：使用现有 `admin` API 做用户管理与审计日志查询。

### 2.2 v1 权限建议（与你现有代码兼容优先）
- 方案 A（v1 极速跑通）：所有已登录用户都可使用 HR 功能。
- 方案 B（建议用于企业落地）：**多租户隔离**，不同 HR 只能看到自己拥有的知识库、JD、Rubric、候选人、评估结果。

本设计按你选择的方向：**多租户隔离（隔离）**，并以 `tenant_id` 作为隔离主键：所有 HR 端点与知识库检索必须校验 `tenant_id`，确保不同公司之间的数据不可见。

---

## 3. HR 工作台：用户如何交互（交互流程 + 关键 UI 状态）

### 3.1 总览页面（建议）
- 顶部导航：`知识库` / `JD 生成` / `Rubric` / `简历评估` / `候选人列表`
- 左侧工作区（可折叠）：当前选择的 `岗位/JobDescription`、当前 `Rubric`、当前 `Standards KB`（或多 KB 组合）
- 右侧核心区：最近任务、最近评估结果、待处理候选人

### 3.2 典型工作流（从 0 到初筛）
1. HR 登录
2. 上传标准文档到知识库（`standards KB`、`rubric docs KB`、可选 `templates KB`）
3. 在 `JD 生成` 页面填写岗位要素，一键生成结构化 DJ（可编辑、保存版本）
4. 配置 Rubric（手动编辑或从 DJ 提取推荐 Rubric，并可二次调整）
5. 在 `简历评估` 页面上传简历（单份），选择：
   - `job_description_id`（或手工输入 job_requirements）
   - `rubric_id`
   - `standards_knowledge_base_ids`（多 KB，支持 standards + rubric docs）
6. 系统生成结构化评分、证据摘录与结论（展示每项分数与阈值判断）
7. HR 在 `候选人列表` 中进行状态流转（reviewing/interview/rejected），并记录原因

---

## 4. 系统架构设计（前后端模块 + 数据流）

### 4.1 数据流与编排（Mermaid）
```mermaid
flowchart TD
  HRUser[HR用户] -->|上传标准文档/规则文档| KBIngest[/api/v1/knowledge/ingest/upload]
  HRUser -->|生成JD| JDGen[/api/v1/hr/job-descriptions/generate]
  HRUser -->|上传简历并评估| ResumeEval[/api/v1/hr/candidates/{id}/evaluations]
  HRUser -->|更新候选人状态| CandidateStatus[/api/v1/hr/candidates/{id}/status]

  JDGen --> KBSelect[选择knowledge_base_ids（多KB）]
  ResumeEval --> ResumeParse[document_parser：简历解析为纯文本]
  JDGen --> RetrievalOrchestrator[RAG 编排器：Small-to-Big + Hybrid + Rerank]
  ResumeEval --> RetrievalOrchestrator

  RetrievalOrchestrator --> PromptPolicy[多策略 Prompt：JSON强约束/多轮校验/证据摘录]
  PromptPolicy --> LLM[核心LLM（RAG链路或专用Prompt链）]

  LLM --> SaveJD[(hr_job_descriptions落库)]
  LLM --> SaveEval[(hr_evaluations落库)]
  LLM --> SaveEvidence[(证据摘录随evaluation_json落库)]

  CandidateStatus --> StatusHistory[(hr_candidate_status_history落库)]
```

### 4.2 后端模块划分（建议）
- `api/v1/hr/*`：HR 业务端点（DJ 生成、Rubric 管理、Candidate 管理、Resume 评估、状态流转）
- `services/hr/*`：业务服务层（拼装输入、选择 RAG 编排策略、调用 LLM、落库、版本管理）
- `schemas/hr/*`：Pydantic 模型（强制 JSON 输出结构）
- `core/rag/*`：复用现有检索能力，并扩展为“编排器”（Small-to-Big / Hybrid / Rerank 三种管道）
- `core/prompts_hr/*`：HR 专用 Prompt 模板（多套、可组合）
- `services/audit_log.py`：审计日志统一写入（不影响主流程）

---

## 5. RAG 三种类型要求（Small-to-Big / Hybrid / Rerank）如何在设计中体现

把“三种 RAG”定义为三类可组合的 **Retriever Pipeline**，并规定每个 HR 端点会选用哪些管道组合。

### 5.1 RAG-1：Small-to-Big（逐步扩展检索 + 逐步细化生成）
适用场景：
- JD 生成：先用小范围上下文得到结构化 outline，再扩大检索补齐职责/要求/合规备注。
- 简历评估：先抽取证据与维度映射（小上下文），再对缺口维度扩大检索口径（大上下文），最终生成分数 JSON。

管道编排（两阶段）：
1. Stage A（Small）：低成本检索（例如 `top_k` 较小 + 更短上下文打包），让 LLM 输出：
   - 关键维度草案（职责/要求的结构 outline）
   - 需要补强的要点（技能缺口维度列表、可能的否决项候选）
2. Stage B（Big）：根据 Stage A 的要点扩大检索范围（更高 `top_k` / 更多查询扩展），并在最终输出中强制：
   - 简历评分每个 criteria 都给出证据摘录与理由
   - 缺口字段必须转化为 `missing_info_requests[]`，禁止“凭空补齐”

### 5.2 RAG-2：Hybrid（关键词/语义混合检索）
适用场景：
- 企业标准文档、Rubric 口径文档常包含术语/条款号/否决项关键短语，纯向量可能漏命中或语义漂移。

Hybrid 的设计要求：
- 关键词侧：基于 Postgres 全文检索（`tsvector` + `tsquery`）或 trigram 近似（取决于你后续落地方式）
- 向量侧：沿用你现有 `embedding_vectors` 的向量检索
- 合并策略（建议）：
  - 关键词 TopN（例如 10）与向量 TopN（例如 10）
  - 去重后按加权分数合成（例如 `score = 0.6*vector_score + 0.4*keyword_score`）

### 5.3 RAG-3：Rerank（精排重排序）
适用场景：
- Hybrid/向量初检往往“看似相关但不够裁判”，需要再排序保证证据质量。

设计要求：
- 先做初检（Hybrid 小范围 TopK）
- 再交给 reranker：
  - v1：用当前 `rerank_enabled` 的结果排序占位（按 score 降序截断）
  - 进阶：接入外部 reranker 输出重分数用于最终截断

### 5.4 三种 RAG 的组合矩阵（必须落地到端点）
- JD 生成端点：Small-to-Big + Hybrid + Rerank
- 简历评估端点：Hybrid + Rerank + Small-to-Big（以“评分-证据-缺口补问”为主线）
- Rubric 推荐/抽取（可选端点）：Small-to-Big + Hybrid（Rerank 可选）

---

## 6. Prompt 策略（多种主流结合）在设计中如何体现

Prompt 策略的核心不是“写得好看”，而是解决四件事：稳定输出、结构化解析、证据可追溯、Rubric 对齐与分数规则化。

### 6.1 Prompt-1：JSON Schema 强约束（只输出 JSON）
要求：
- LLM 只输出 JSON，不输出 Markdown、解释、前缀/后缀文本
- 后端用 Pydantic 校验；失败进入“JSON 修复策略”

适用端点：
- JD 生成输出
- Rubric 结构化输出（若做抽取/推荐）
- 简历评估输出（最关键）

### 6.2 Prompt-2：Multi-pass（draft-critique-revise）
要求：
1. Draft：先输出初稿 JSON（outline 或临时分数）
2. Critique：检查证据完整性与口径一致性：
   - criteria 是否都有证据摘录
   - evidence_quotes 是否来自 resume_text
   - score 与 score_scale 是否匹配
3. Revise：只修不合格字段，输出最终 JSON

适用端点：
- 简历评估（防止缺证据/乱打分）
- JD 生成（防止结构漏项）

### 6.3 Prompt-3：Rubric 对齐的“规则化打分”
要求：
- 简历评估必须依据 rubric_json 中的 criteria 定义与 score_scale 文本解释
- 模型输出 `criteria_scores`，并通过固定规则计算 `overall_score` 的来源解释（可在 reason 中给计算口径，不展示内部推理链）

适用端点：
- 简历评估

### 6.4 Prompt-4：证据摘录与可追溯引用
要求：
- 每个 criteria_scores 必须包含 `evidence_quotes[]`（简历原文片段）
- 每个 reason 必须能被证据支持（设计层面可强制：reason 中出现 quote 中关键词）

适用端点：
- 简历评估

### 6.5 Prompt-5：检索上下文分层注入（避免上下文污染）
要求：
- standards_context 仅用于解释“评分口径/否决项定义”
- resume_text 仅用于抽证据与对应评分
- 禁止把 standards_context 当成 resume evidence

适用端点：
- 简历评估
- JD 生成（用于合规备注）

### 6.6 Prompt-6：证据门控（Evidence Gating）（v2 强制）
要求：
- 对每个 criteria 必须输出 `evidence_quotes[]`（来自 `resume_text` 原文片段）。
- 若证据不足（无法从 `resume_text` 找到可支撑该 criteria 的片段）：
  - `score` 只能落入保守/低置信区间（不得强行高分）
  - 必须在 `missing_info_requests[]` 给出“需要补问”的可操作问题，并与该 criteria 精确对应
- 禁止使用通用经验替代证据（Critique 阶段发现将触发 JSON Repair / rerun）。

适用端点：
- 简历评估（核心）

### 6.7 Prompt-7：JSON Repair（失败可修复，不重写）
触发条件：
- LLM 输出 JSON 不可解析
- 或字段缺失/类型错误

Repair 要求：
- 只修 schema/字段错误
- 不允许改变已生成的证据引用与评分口径（如必须调整则必须标记 `repair_changed_fields`）

---

## 7. 后端 API 设计（端点 + 请求/响应字段清单）

> 端点路径建议统一挂载在 `api/v1/hr/*`。

### 7.1 HR 知识库管理（复用已有）
- 继续使用：
  - `POST /api/v1/knowledge`
  - `POST /api/v1/knowledge/ingest/upload`
  - `GET /api/v1/knowledge`

### 7.2 JD 生成（新增）
- `POST /api/v1/hr/job-descriptions/generate`

请求字段（建议）：
- `job_title: string`
- `department?: string`
- `job_level?: string`
- `job_requirements: string`
- `knowledge_base_ids: string[]`（多 KB）
  - 校验：所有 KB ID 必须属于当前 `tenant_id`，否则返回 `TENANT_FORBIDDEN`（或 404 隐藏存在性）
- `output_style?: "concise" | "formal" | "salesy"`
- `output_format: "sections" | "full_text"`
- `options?: { use_rag_strategy?: "small_to_big" | "hybrid" | "hybrid_rerank" | "auto" }`

响应字段：
- `job_description_id: string`
- `version: number`
- `dj_json: { dj_title, summary, responsibilities[], requirements[], compliance_notes[] }`
- `dj_text?: string`
- `used_knowledge_base_ids: string[]`
- `retrieval_trace?: { stages: [...], top_quotes?: [...] }`（可选用于 HR 复核）

审计日志 action：
- `hr.dj.generate`

### 7.3 Rubric 管理（新增）
- `POST /api/v1/hr/rubrics`
- `GET /api/v1/hr/rubrics?job_description_id=...`
- `PATCH /api/v1/hr/rubrics/{rubric_id}`

Rubric 请求核心字段：
- `name: string`
- `rubric_json: object`（强制 JSON 存储）
- `pass_threshold: number`
- `interview_threshold: number`

审计日志 action：
- `hr.rubric.create`
- `hr.rubric.update`（如需要）

### 7.4 候选人管理 + 状态流转（新增）
- `POST /api/v1/hr/candidates`
- `GET /api/v1/hr/candidates?status=&job_description_id=`
- `GET /api/v1/hr/candidates/{candidate_id}`
- `POST /api/v1/hr/candidates/{candidate_id}/evaluations`
- `GET /api/v1/hr/candidates/{candidate_id}/evaluations`
- `POST /api/v1/hr/candidates/{candidate_id}/status`

候选人状态建议：
- `new`
- `reviewing`
- `interview`
- `rejected`

审计日志 action：
- `hr.resume.parse`
- `hr.resume.evaluate`
- `hr.candidate.status_change`

### 7.5 简历评估（新增，单份 MVP）
- `POST /api/v1/hr/candidates/{candidate_id}/evaluations`

请求字段（建议）：
- `resume_file: UploadFile`（`.txt/.docx/.pdf`，pdf 需文字层）
- `job_description_id?: string`
- `job_requirements?: string`（与 job_description_id 二选一）
- `rubric_id: string`
- `standards_knowledge_base_ids: string[]`（多 KB）
  - 校验：所有 KB ID 必须属于当前 `tenant_id`，且 rubric/candidate/job_description 同样属于当前 tenant
- `options?: { scoring_mode?: "strict" | "balanced"; use_rag_strategy?: "auto" }`

响应字段（强制结构化）：
- `evaluation_id: string`
- `overall_score: number`（0-100）
- `confidence_level: "high" | "medium" | "low"`（由 evidence gating 决定）
- `evidence_coverage_ratio: number`（0~1：证据覆盖的 criteria 占比）
- `criteria_scores[]`：
  - `criterion_name: string`
  - `score: number`
  - `reason: string`
  - `evidence_quotes[]: string[]`（简历原文片段）
  - `confidence: "high" | "medium" | "low"`（单维度证据门控结果）
- `summary: string`
- `recommendation: "interview" | "hold" | "reject"`
- `risk_flags[]: string[]`
- `missing_info_requests[]: string[]`
- `used_standards_kb_ids: string[]`
- `retrieval_trace?: { hybrid: ..., rerank: ..., small_to_big: ... }`（可选）

---

## 8. 数据模型（新增表结构建议）

> 你当前数据库是 `users/conversations/messages/knowledge_* /document_chunks/user_profiles/user_logs/...` 体系。

### 8.1 隔离版（建议完整版字段）
> 关键：知识库（`knowledge_bases`/文档/向量）与 HR 业务域表都必须带 `tenant_id`。
> 在向量检索阶段，必须按 `tenant_id` 过滤（否则可能出现跨公司口径串台）。

1. `knowledge_bases`（知识库表需调整/扩展）
   - `id`
   - `tenant_id`
   - `name`
   - `created_at`

   说明：
   - `knowledge_documents` / `document_chunks` / 向量（`embedding_vectors.metadata_json`）必须保证检索阶段能确定 tenant_id（建议：在 `metadata_json` 里冗余 tenant_id，检索时直接过滤）。

2. `hr_job_descriptions`
   - `id`
   - `tenant_id`
   - `job_title`
   - `department?`
   - `job_level?`
   - `input_payload_json`
   - `dj_json`（强制）
   - `dj_text?`
   - `recommended_rubric_json?`
   - `version`
   - `created_at`

3. `hr_rubrics`
   - `id`
   - `tenant_id`
   - `job_description_id?`
   - `name`
   - `rubric_json`（强制）
   - `pass_threshold`
   - `interview_threshold`
   - `created_at`, `updated_at`

4. `hr_candidates`
   - `id`
   - `tenant_id`
   - `name?`
   - `email?`
   - `phone?`
   - `source?`
   - `created_at`

5. `hr_resumes`
   - `id`
   - `candidate_id`
   - `tenant_id`
   - `filename`
   - `raw_text`（建议截断/压缩策略可配置）
   - `parsed_at`
   - `parse_error?`

6. `hr_evaluations`
   - `id`
   - `candidate_id`
   - `tenant_id`
   - `job_description_id?` 或 `job_requirements_snapshot_json`
   - `rubric_id`
   - `standards_kb_ids`（数组或 JSON）
   - `evaluation_json`（强制）
   - `overall_score`
   - `created_at`

7. `hr_candidate_status_history`
   - `id`
   - `candidate_id`
   - `tenant_id`
   - `from_status`
   - `to_status`
   - `note?`
   - `created_at`

---

## 9. 前端页面设计（Next.js）与用户交互细节

### 9.1 页面清单
- `app/hr/page.tsx`：HR 工作台入口（列表 + 快捷入口）
- `app/hr/knowledge/page.tsx`：KB 列表 + 上传入口（复用已有 KB API）
- `app/hr/job-descriptions/page.tsx`：JD 列表与版本选择
- `app/hr/job-descriptions/[id]/edit/page.tsx`：JD 编辑与版本差异（可选）
- `app/hr/rubrics/page.tsx`：Rubric 列表 + 新建/编辑
- `app/hr/candidates/page.tsx`：候选人列表（状态筛选 + 总分排序）
- `app/hr/candidates/[id]/evaluate/page.tsx`：上传简历并发起评估（显示进度 + JSON 结构化结果）
- `app/hr/candidates/[id]/detail/page.tsx`：评估历史、评分明细、证据摘录、重新评估入口

### 9.2 关键交互组件行为规范
- `TaskProgressCard`
  - 输入：`task_id` 或 `evaluation_id`
  - 展示：progress、message、失败原因
  - 操作：失败时显示“重新生成/更换标准 KB”按钮
- `JsonStrictViewer`
  - 只读展示 JSON（必要时提供“折叠层级”）
  - 禁止自由编辑，避免结构破坏导致下次计算失败
- `EvidenceQuotesList`
  - 每条证据显示对应 criteria 名称
  - 支持“证据在简历中定位高亮”（可选增强）
- `ThresholdBadge`
  - 显示 overall_score 与阈值 pass/interview 的相对关系
- `StatusStepper`
  - 变更候选人状态时必须输入 `note`（否则不给提交）

### 9.3 生成/评估的 UI 交互（以简历评估为例）
1. HR 选择 rubric、选择多个 standards KB
2. 上传简历，选择 job_description_id
3. 点击“开始初筛”
4. 前端展示：
   - `解析中`（若同步则显示加载态；若异步则轮询 progress）
   - `检索中`（可选：显示 hybrid/rerank/small-to-big 的阶段标签）
   - `评分中`
5. 返回结果后展示：
   - overall_score + recommendation
   - criteria_scores（表格/卡片样式）
   - evidence_quotes（可展开）
   - missing_info_requests（用于 HR 二次补问）

---

## 10. 功能设计图补充：端点时序图（突出三类 RAG）

### 10.1 简历评估时序（突出 Hybrid + Rerank + Small-to-Big）
```mermaid
sequenceDiagram
  participant HR as HR前端
  participant API as hr评估API
  participant Parser as document_parser
  participant Orchestrator as RAG编排器
  participant Retriever as Hybrid/Vector Retriever
  participant Reranker as Reranker
  participant LLM as LLM评分链
  participant DB as DB落库

  HR->>API: 上传 resume_file + rubric_id + standards_kb_ids[] + job_description_id
  API->>Parser: parse_file_to_text()
  Parser-->>API: resume_text
  API->>Orchestrator: run(small_to_big + hybrid + rerank, resume_text + rubric + standards_context)

  Orchestrator->>Retriever: Hybrid检索（keyword+vector）
  Retriever-->>Orchestrator: 初检片段（含 score）
  Orchestrator->>Reranker: rerank(初检片段)
  Reranker-->>Orchestrator: 精排 Top片段

  Orchestrator->>LLM: StageA Small 抽取 evidence + criteria mapping（JSON）
  LLM-->>Orchestrator: missing_points / evidence_list

  Orchestrator->>Retriever: StageB Big 再检索（按缺口扩展）
  Orchestrator->>LLM: 最终评分输出（强约束 JSON + evidence_quotes + overall_score）
  LLM-->>API: evaluation_json
  API->>DB: 保存 hr_resumes + hr_evaluations + status（如需要）
  API-->>HR: 返回 structured evaluation
```

### 10.2 JD 生成时序（突出 Small-to-Big）
```mermaid
sequenceDiagram
  participant HR as HR前端
  participant API as JD生成API
  participant Orchestrator as RAG编排器
  participant Retriever as Hybrid Retriever
  participant Reranker as Reranker
  participant LLM as LLM JD链
  participant DB as DB落库

  HR->>API: job_title + job_requirements + knowledge_base_ids[]
  API->>Orchestrator: orchestrate(small_to_big + hybrid + rerank)

  Orchestrator->>Retriever: StageA Small 检索
  Retriever-->>Orchestrator: 小上下文片段
  Orchestrator->>LLM: 输出 JD outline（JSON）
  LLM-->>Orchestrator: outline + missing_points

  Orchestrator->>Retriever: StageB Big 检索（基于 missing_points 扩展）
  Orchestrator->>Reranker: rerank（可选或强制）
  Orchestrator->>LLM: 输出完整 DJ（JSON + 可选 dj_text）
  LLM-->>API: dj_json
  API->>DB: 保存 hr_job_descriptions（version）
  API-->>HR: 返回并进入编辑/复核入口
```

---

## 11. 与你现有代码的对齐点（实现落地时如何接）

### 11.1 复用你现有能力
- 知识库上传/入库：`backend/app/api/v1/knowledge.py` + `backend/app/services/knowledge_base.py`
- 文档解析：`backend/app/core/document_parser.py`
- RAG 检索骨架：`backend/app/services/rag.py` + `backend/app/core/rag/retrieval.py`
- Prompt/链路骨架：`backend/app/core/prompts.py` + `backend/app/core/llm_chain.py`
- 审计日志：`backend/app/services/audit_log.py`

### 11.2 设计为什么不依赖 `/api/v1/chat`
- 因为你当前 `/chat` 的请求体不包含 `knowledge_base_id` 参数；在 HR 场景里这会造成“检索混检所有知识库”的口径风险。
- 本设计要求：JD 生成与简历评估必须走“专用 HR 端点”，端点内部显式控制多 KB、检索策略与上下文分区。

---

## 12. 最后：我需要你确认的两个实现开关（不影响这份 md 的设计）

1. **是否把 JD 生成/简历评估做成异步任务（task_id + 轮询）**？  
   - 推荐：做成异步（JD 生成/简历评估都返回 `202 { task_id }`），统一前端轮询体验；失败返回 `error_code + repair_hint` 以支持一键重试（严格模式）。
2. **多租户隔离是否也要作用到知识库 KB 的访问控制**？  
   - 推荐：需要，且以 `tenant_id` 为隔离主键；所有 HR 端点与知识库检索都必须校验 `tenant_id`，避免跨公司口径串台。

（你确认后，我再进入“真正开始实现”阶段。）

---

## 13. 详细功能结构图（前后端 + 业务流程）

### 13.1 前后端分层功能结构图（Functional Layer Structure）
```mermaid
flowchart TD
  subgraph FE[前端（Next.js）]
    FE_HR[HR工作台入口]
    FE_KB[知识库页]
    FE_JD[JD生成页]
    FE_RUBRIC[Rubric页]
    FE_CAND[候选人列表页]
    FE_EVAL[候选人评估页]
    FE_DETAIL[候选人详情页]
  end

  subgraph BE[后端（FastAPI）]
    BE_API[api/v1/hr/* 路由层]
    BE_SVC[services/hr/* 业务服务层]
    BE_CORE[core/*（RAG/Prompt/LLM/解析）]
    BE_AUDIT[统一审计日志写入]
  end

  subgraph CORE[核心能力子系统]
    CORE_PARSER[document_parser：解析文件->纯文本]
    CORE_RAG[core.rag：retrieval + 编排器]
    CORE_VECTOR[pgvector：embedding_vectors 检索]
    CORE_PROMPT[Prompt策略：JSON强约束 + Multi-pass]
    CORE_LLM[LLM生成：JD/评分]
    CORE_KB[knowledge store：/knowledge 管理的向量与元数据]
  end

  FE_HR --> FE_KB
  FE_HR --> FE_JD
  FE_HR --> FE_RUBRIC
  FE_HR --> FE_CAND
  FE_CAND --> FE_EVAL
  FE_CAND --> FE_DETAIL

  FE_KB -->|HTTP| BE_API
  FE_JD -->|HTTP| BE_API
  FE_RUBRIC -->|HTTP| BE_API
  FE_EVAL -->|HTTP| BE_API
  FE_DETAIL -->|HTTP| BE_API

  BE_API --> BE_SVC
  BE_SVC --> BE_AUDIT

  BE_SVC --> CORE_KB
  BE_SVC --> CORE_PARSER
  BE_SVC --> CORE_RAG
  BE_SVC --> CORE_PROMPT
  BE_SVC --> CORE_LLM

  CORE_RAG --> CORE_VECTOR
```

### 13.2 JD 生成功能结构图（体现 Small-to-Big + Hybrid + Rerank）
```mermaid
flowchart TD
  JD_IN[HR输入：job_title + job_requirements + knowledge_base_ids[]]
  JD_API[/api/v1/hr/job-descriptions/generate]
  JD_SVC[services/hr/job_descriptions]
  JD_RETR[检索编排器：Small-to-Big + Hybrid + Rerank]

  subgraph STAGE_A[StageA Small（先小后大）]
    JD_Q1[Q1：从requirements抽取结构化要点（outline topics）]
    JD_KB1[检索：Hybrid检索（keyword+vector）取TopN]
  end

  subgraph STAGE_B[StageB Big（按缺口扩展检索）]
    JD_Q2[Q2：根据StageA缺口生成扩展查询（missing_points）]
    JD_KB2[检索：Hybrid检索 + Rerank精排]
  end

  JD_PROMPT[Prompt策略：JSON强约束 + Draft-Critique-Revise]
  JD_LLM[LLM：生成 dj_json（结构化） + 可选 dj_text]
  JD_SAVE[落库：hr_job_descriptions（version）]
  JD_OUT[返回：dj_json + 证据/trace(可选) + used_kb_ids]

  JD_IN --> JD_API --> JD_SVC --> JD_RETR
  JD_RETR --> STAGE_A --> STAGE_B
  STAGE_B --> JD_PROMPT --> JD_LLM --> JD_SAVE --> JD_OUT
```

### 13.3 简历评估功能结构图（体现 Hybrid + Rerank + Small-to-Big + 证据摘录）
```mermaid
flowchart TD
  RES_IN[HR输入：resume_file + job_description_id/job_requirements + rubric_id + standards_kb_ids[]]
  RES_API[/api/v1/hr/candidates/{candidate_id}/evaluations]
  RES_SVC[services/hr/evaluations]

  RES_PARSE[document_parser：解析简历 -> resume_text]
  RES_RUBRIC[读取 rubric_json：criteria + weight + score_scale + thresholds]
  RES_RETR[检索编排器：Hybrid + Rerank + Small-to-Big]

  subgraph RETR_STAGE1[Retrieval Stage1（Hybrid初检）]
    RES_HYB1[Hybrid检索（keyword+vector）定位“评分口径/否决项/关键词定义”]
    RES_INIT[取初筛TopK候选片段（用于对齐口径）]
  end

  subgraph RETR_STAGE2[Rerank（精排）]
    RES_RER[对初筛片段 rerank 精排，提升证据质量]
  end

  subgraph RETR_STAGE3[Small-to-Big（证据不足再扩大）]
    RES_SMALL[StageA Small：抽取 criteria evidence_quotes + 维度映射（JSON draft）]
    RES_GAP[识别缺口 missing_info_requests（缺证据/缺口径）]
    RES_BIG[StageB Big：基于 missing_info_requests 扩展检索范围再补齐]
  end

  RES_PROMPT[Prompt策略：JSON强约束 + Multi-pass Critique/Revise + Rubric对齐打分]
  RES_LLM[LLM：输出 evaluation_json（含 overall_score + criteria_scores + evidence_quotes）]
  RES_SAVE[落库：hr_resumes + hr_evaluations]
  RES_OUT[返回：评分明细 + evidence + 建议补问]

  RES_IN --> RES_API --> RES_SVC
  RES_SVC --> RES_PARSE --> RES_RETR
  RES_SVC --> RES_RUBRIC
  RES_RETR --> RETR_STAGE1 --> RETR_STAGE2 --> RETR_STAGE3
  RETR_STAGE3 --> RES_PROMPT --> RES_LLM --> RES_SAVE --> RES_OUT
```

### 13.4 候选人状态流转功能结构图（State Machine）
```mermaid
flowchart TD
  ST_NEW[new]
  ST_REVIEW[reviewing]
  ST_INTERVIEW[interview]
  ST_REJECT[rejected]

  ST_NEW -->|HR提交评估结果| ST_REVIEW
  ST_REVIEW -->|HR决定进入面试| ST_INTERVIEW
  ST_REVIEW -->|HR决定拒绝| ST_REJECT
  ST_INTERVIEW -->|（可选）HR复评后调整| ST_REVIEW
  ST_INTERVIEW -->|（可选）HR最终拒绝| ST_REJECT

  ST_NEW -->|每次状态变更写入 note| HS[hr_candidate_status_history]
  ST_REVIEW -->|每次状态变更写入 note| HS
  ST_INTERVIEW -->|每次状态变更写入 note| HS
  ST_REJECT -->|每次状态变更写入 note| HS
```

### 13.5 前端交互流程图：评估简历（用户怎么点、系统怎么回）
```mermaid
flowchart TD
  U1[HR选择岗位 JD / 或手工 requirements]
  U2[HR选择 rubric 与 standards_kb_ids（可多选）]
  U3[HR上传 resume_file]
  U4[点击“开始初筛”]

  S1[前端显示：解析中/检索中/评分中（阶段标签）]
  S2[后端解析简历 -> 运行 Hybrid+Rerank+Small-to-Big]
  S3[LLM输出严格 evaluation_json]
  S4[前端渲染：overall_score + recommendation + criteria_scores + evidence_quotes]
  S5[HR复核：必要时“重新评估”（选择新的 rubric 或 standards_kb_ids）]
  S6[HR更新状态：reviewing/interview/rejected + note]

  U1 --> U2 --> U3 --> U4
  U4 --> S1 --> S2 --> S3 --> S4 --> S5 --> S6
```

---

以上图已经把你要求的关键点都显式体现了：`Small-to-Big`、`Hybrid`、`Rerank` 三种 RAG 管道，以及多套 Prompt 策略（JSON 强约束、Multi-pass、Rubric 对齐、证据摘录、分层上下文注入）。

## 14. Tool-Chat 聊天页的“可玩性”与页面跳转（基于你选择：B 对话为主 + A 自动执行一次）

### 14.1 Chat 页的定位（不是聊天，是“意图工具工作台”）
- HR 可以自然对话，但最终每一次“生成/评估/解释/补问”都必须落到结构化卡片。
- 每个结构化卡片都带证据门控结果（`confidence_level`、`evidence_coverage_ratio`），HR 才能决定是否可信或需要补问。

### 14.2 从首页一键跳聊天页：Deep Link + Auto-run
- 路由示例：`/hr/chat?intent=dj_generate&jobTitle=...&jobRequirements=...&knowledgeBaseIds=...`
- 聊天页启动时读取 URL 参数：
  - 若必填参数齐全：**自动发起一次对应 intent 的生成任务**（返回 task_id -> 轮询 -> done）
  - 若参数不齐：先进入“选择题式补齐”（由 intent 驱动参数 slot filling），再 auto-run

#### 自动执行一次时序图
```mermaid
sequenceDiagram
  participant Home as 首页
  participant Router as 路由
  participant Chat as Tool-Chat
  participant API as HR后端
  participant Task as worker

  Home->>Router: 点击“生成DJ/初筛”
  Router->>Chat: 打开 /hr/chat?intent=...&params=...
  Chat->>API: auto-run 发起（POST hr/...）
  API-->>Chat: 202 { task_id }
  loop 轮询
    Chat->>API: GET hr/tasks/{task_id}
  end
  API-->>Chat: done（带结构化 dj_json / evaluation_json 或返回对象 id）
  Chat-->>Home: 在聊天流中插入结构化卡片
```

### 14.3 Tool-Chat 的 intent 列表（与端点映射）
- `dj_generate`：触发 JD 生成（Small-to-Big + Hybrid + Rerank）
- `dj_rewrite`：触发 DJ 改写/合规优化（仍走 Small-to-Big + Hybrid + Rerank）
- `resume_evaluate`：触发简历初筛评估（Hybrid + Rerank + Small-to-Big Evidence Gating）
- `resume_justify`：解释某 criteria 的评分依据（证据摘录优先，Rerank 提升证据质量）
- `missing_info_questions`：把 gaps 转成可直接用于面试的补问清单（证据不足 -> 更贴 rubric 裁判点）

### 14.4 Chat 页输出卡片（必须可复核）
- DJ 卡片
  - `dj_json` / `dj_text`（可折叠）
  - `version`
- Evaluation 卡片（核心）
  - `overall_score` + `recommendation`
  - `criteria_scores[]`：每项带 `score`、`reason`、`evidence_quotes[]`、`confidence`
  - `missing_info_requests[]`：可复制
  - `confidence_level` + `evidence_coverage_ratio`：用于 HR 判断“可信度”

### 14.5 失败可修复体验（推荐默认策略：一键重试）
- JSON 校验失败 / schema 违规：
  - UI 默认提供“一键重试（严格模式）”
  - 后端返回 `error_code + repair_hint`，hint 指导 HR：优先检查 rubric 是否匹配、standards KB 是否足够、是否需要换更完整的简历文本
- 解析失败（如 PDF 无文字层）：
  - 明确展示原因并给替代上传建议（`.txt/.docx` 优先）


