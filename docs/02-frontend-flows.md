# 前端交互设计（Next.js）与用户体验流程

## 页面架构（建议路由）
- `app/hr/page`：HR 工作台入口（最近任务/最近评估/快捷入口）
- `app/hr/knowledge/page`：知识库 KB 列表 + 上传入口（复用现有 knowledge API）
- `app/hr/job-descriptions/page`：JD 列表 + 版本选择 + 一键“生成到聊天页”
- `app/hr/rubrics/page`：Rubric 列表 + 编辑器
- `app/hr/candidates/page`：候选人列表（status 筛选 + overall_score 排序）
- `app/hr/candidates/[id]/evaluate/page`：上传简历并触发评估（异步）
- `app/hr/candidates/[id]/detail/page`：评估历史 + 证据摘录 + 状态流转
- `app/hr/chat/page`：Tool-Chat（意图驱动，不只是聊天）

## 多租户 UI 行为
- 初始化加载后端返回 `tenant` 范围数据（KB/JD/Rubric/Candidate 均带 tenant 过滤）
- 若用户属于多个 tenant：提供“切换公司”下拉框（切换后清空当前页面 state 并重拉数据）

---

## 1) 关键交互：首页一键生成 DJ -> 自动跳聊天页（deep link + auto-run）

### 用户流程图
```mermaid
sequenceDiagram
  participant Home as 首页
  participant Router as 路由
  participant Chat as Tool-Chat
  participant API as 后端 HR 端点
  Home->>Router: 点击“生成DJ”（搜索框/按钮，带 job_title/job_requirements/kbIds）
  Router->>Chat: 跳转 /hr/chat?intent=dj_generate&params...
  Chat->>API: （auto-run）发起 DJ 生成任务，返回 task_id
  Chat->>Chat: 展示阶段条：Hybrid->Rerank->Small-to-Big->JSON
  API-->>Chat: GET task 轮询 done（返回 job_description/version/dj_json）
  Chat-->>Home:（可选）返回“生成成功”提示与入口
```

### 失败重试体验（设计原则）
- 若 JSON schema 校验失败：
  - 默认策略：在聊天页提供“一键重试（严格模式）”
- 若参数缺失：
  - 提供“选择题补齐”（例如只差 rubric_id 或 standards_kb_ids）

---

## 2) 候选人简历评估页面（异步任务 + 结构化卡片展示）

### 用户流程图（从点击到展示）
```mermaid
flowchart TD
  A[HR选择 job_description_id 或 job_requirements] --> B[HR选择 rubric_id]
  B --> C[HR选择 standards_knowledge_base_ids（多 KB）]
  C --> D[上传 resume_file .txt/.docx/.pdf]
  D --> E[点击“开始初筛”]
  E --> F[API 返回 202 + task_id]
  F --> G[前端轮询任务状态]
  G --> H[done：渲染 evaluation 卡片]
  H --> I[展示 evidence_quotes + criteria_scores + missing_info_requests]
  I --> J[HR 更新候选人状态（必须 note）]
```

### 展示字段建议（用于“可解释、可复核”）
- `overall_score` + `recommendation`
- 每个 `criteria_scores`：
  - `score`
  - `reason`（引用证据关键词）
  - `evidence_quotes[]`（可展开/可定位）
- `missing_info_requests[]`：按 criteria 维度分组排序
- `retrieval_trace`（可选但推荐用于信任）：标注 Hybrid / Rerank / Small-to-Big 阶段标签

---

## 3) 候选人详情页面（复核与重新评估）
- 评估历史列表：展示 rubric 版本、standards KB 组合、overall_score 与推荐结论
- 单次评估详情：
  - 证据摘录
  - 缺口补问
  - 风险标记（risk_flags）
- “重新评估”：
  - 允许替换 rubric 或 standards KB 后一键重跑（仍保留旧版本用于对比）

