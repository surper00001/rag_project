# Prompt 规格说明（v2）：多策略主流结合 + 证据门控 + JSON Repair

## 为什么要“多策略”
- RAG 的证据可能不足、口径可能偏移、LLM 可能输出不符合 schema。
- 所以需要 Prompt 组合来“修复”和“约束”：
  - 结构化输出强约束（JSON Strict）
  - 多轮生成校验（Multi-pass）
  - rubric 对齐规则化打分
  - 证据门控（Evidence Gating）
  - 失败可修复（JSON Repair）

---

## 公共 Prompt 变量（端到端统一约定）
- `tenant_standard_context`：standards_context（来自 tenant KB 检索）
- `resume_text`：简历纯文本
- `job_requirements` / `job_input`：JD 输入要点
- `rubric_json`：评分体系定义
- `pipeline_trace`：可选，用于解释阶段标签（不必向 HR 展示内部细节）

---

## Prompt Policy 组合（强制执行）

### Policy-1：JSON Strict（只输出 JSON）
- 规则：
  - 不允许 Markdown
  - 不允许前后缀解释
  - 输出必须匹配后端 Pydantic schema
- 修复触发：
  - 校验失败进入 Policy-5 JSON Repair

### Policy-2：Multi-pass（Draft-Critique-Revise）
- Pass A Draft：
  - JD：输出 dj_json 草案（职责/要求骨架）
  - Resume：输出 criteria_scores draft + evidence_quotes draft + gaps draft
- Pass B Critique：
  - 检查证据门控规则：
    - `evidence_quotes` 是否来自 resume_text 原文片段
    - 是否每个 criteria 都有证据（允许空但必须标低置信度并进入 missing_info_requests）
    - score 是否符合 score_scale 口径（文本解释层面）
- Pass C Revise：
  - 只修不合格字段，禁止重写整段内容导致漂移

### Policy-3：Evidence Gating（证据门控）
- 规则（硬约束）：
  - 若某 criteria 缺证据：
    - `score` 必须处于最低置信档位（例如“保守分/低置信范围”）
    - 必须在 `missing_info_requests[]` 给出“补问问题”
  - 不允许用 standards_context 或通用经验“硬推断”简历能力

### Policy-4：Rubric Alignment（规则化打分与一致性）
- 规则（设计层建议）：
  - `overall_score` 必须由 criteria_scores 按权重计算得到（可由后端计算或在 reason 中写出可核对口径）
  - recommendation 必须依据 thresholds（pass_threshold / interview_threshold）

### Policy-5：JSON Repair（schema 修复）
- 触发条件：
  - LLM 输出 JSON 不可解析或字段缺失
- Repair 要求：
  - 只修 schema 问题
  - 不允许改变原证据引用（或改变需标注为“修复导致引用变更”）

---

## 区分上下文：分层注入（防止证据污染）
- `standards_context` 用途：评分口径/否决项定义/合规说明
- `resume_text` 用途：证据摘录/证据与 criteria 的映射/分数支撑
- 在 Critique 阶段强制检查：
  - 如果 evidence_quotes 没有来自 resume_text 原文片段，则进入 gaps 并触发修复或缺口输出。

---

## Prompt 输出 schema（设计层要求，给后端校验）
### Resume evaluation_json（核心字段）
- `overall_score`：0-100
- `criteria_scores[]`：
  - `criterion_name`
  - `score`（按 rubric）
  - `reason`（必须能从 evidence_quotes 找到依据关键词）
  - `evidence_quotes[]`（来自 resume_text）
  - `confidence`：high/medium/low（来自 evidence gating）
- `summary`、`recommendation`、`risk_flags[]`
- `missing_info_requests[]`（必须可操作、面向面试追问）
- 可选：`retrieval_trace`（stage 标签）

---

## 失败可修复策略（HR 视角）
- 若 evidence_gate 导致大量 low confidence：
  - Repair 失败则提示 HR：补充 standards KB 或允许上传更完整简历版本。
- 若 JSON Repair 成功但证据较弱：
  - UI 显示 confidence=low 并引导 HR 进行补问。

