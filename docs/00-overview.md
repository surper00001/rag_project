# HR 智能系统（v2 设计全景）

## 目标
- HR 上传企业标准与评分文档（作为知识库 KB），系统自动：
  - 生成岗位 DJ（岗位描述）
  - 配置/解释 Rubric（评分体系口径）
  - 上传简历并进行初筛评估（结构化打分、证据摘录、缺口补问建议）
- HR 在“候选人列表”进行状态流转与复核（写入状态历史，确保可追溯）。

## 关键约束（来自你前端体验与后端能力）
- 需要 **多租户隔离**：每个公司/tenant 只能访问自己的 KB 与 HR 业务数据。
- 需要 **三类 RAG 都体现且可落地**：
  - `Small-to-Big`：两阶段检索与证据/缺口闭环
  - `Hybrid`：关键词 + 向量混合检索（对齐术语/条款号）
  - `Rerank`：精排提高证据质量与相关性
- 需要 **Prompt 策略多种主流结合**，并且要“工程化可控”：
  - `JSON Strict`：输出只允许 JSON；校验失败进入 JSON Repair
  - `Multi-pass（Draft-Critique-Revise）`：先草案再 Critique，再修复
  - `Evidence Gating`：强证据门控（缺证据只能输出低置信与缺口补问，不允许硬补）
  - `Rubric Alignment`：分数与 score_scale/阈值口径一致（并可追溯）
- 聊天页不仅聊天，而是 **Tool-Chat（意图驱动）**：
  - 你从首页一键生成 DJ，会自动跳转聊天页并**自动执行一次**生成任务（deep link + auto-run）。

## 文档结构（你可以按顺序读）
1. `00-overview`：全景与原则
2. `01-tenant-and-data-model`：多租户隔离与数据模型（访问校验规则）
3. `02-frontend-flows`：前端页面交互、深链接口与失败重试体验
4. `03-backend-api-and-tasks`：后端端点、任务协议、错误码规范、时序图
5. `04-rag-strategy`：Small-to-Big / Hybrid / Rerank 的阶段输入输出与映射矩阵
6. `05-prompt-spec`：Prompt 变量约定与输出 schema 强约束策略（含 Repair）
7. `06-tool-chat`：聊天页工具动作、intent 路由、卡片渲染与可玩性增强点

---

## 全局架构数据流（结构图）
```mermaid
flowchart TD
  HR[HR 用户] -->|上传标准/评分文档| KBIngest[/api/v1/knowledge/ingest/upload]
  HR -->|生成 DJ 或评估简历| HRTool[Tool-Chat / HR 业务端点]

  HRTool --> Parser[document_parser：文件->纯文本]
  HRTool --> Retrieval[三类 RAG 编排器]
  Retrieval --> LLM[LLM：DJ/评分 JSON 输出]

  LLM --> SaveJD[(hr_job_descriptions 落库)]
  LLM --> SaveEval[(hr_evaluations 落库)]
  LLM --> SaveEvidence[(证据摘录与缺口落库)]

  HR --> Status[状态流转写入]
  Status --> StatusHistory[(hr_candidate_status_history 落库)]
```

---

## 设计核心原则（一句话版）
- **检索给口径，证据给分数，缺口给补问，JSON 给落库。**

