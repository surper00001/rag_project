# Tool-Chat 设计（聊天页不是聊天，而是意图工具工作台）

## 模式定义（你选择 B：对话为主）
- HR 可以自然说，但每次执行最终都落到“结构化动作”（生成 DJ/评估简历/解释评分/补问缺口）。
- 输出以“卡片结构”呈现：DJ/evaluation JSON 与证据可复核。

## 自动执行一次（你选择 A：deep link 满参直接 auto-run）

### 启动时序
```mermaid
sequenceDiagram
  participant Home as 首页
  participant Router as 路由
  participant Chat as Tool-Chat
  participant API as HR后端
  participant Task as worker

  Home->>Router: 点击生成 DJ（带 intent + params）
  Router->>Chat: 打开 /hr/chat?intent=dj_generate&params...
  Chat->>API: （auto-run）发起任务
  API-->>Chat: 202 { task_id }
  Chat->>API: 轮询任务状态
  API-->>Chat: done（返回结构化结果）
  Chat-->>HR: 渲染 DJ 卡片 + 可编辑/可追问入口
```

---

## Intent 路由与工具动作（与后端端点映射）
> 设计原则：Tool-Chat 只做“意图翻译与参数 slot 填充”，真正业务逻辑由 `api/v1/hr/*` 完成。

### 核心 intent 列表（最少集合）
- `dj_generate`：生成 DJ（Small-to-Big + Hybrid + Rerank）
- `dj_rewrite`：改写 DJ（仍保持 Small-to-Big + Hybrid + Rerank）
- `resume_evaluate`：简历初筛（Hybrid + Rerank + Small-to-Big + Evidence Gating）
- `resume_justify`：解释某 criteria 的评分依据（证据摘录优先，Rerank 提高证据质量）
- `missing_info_questions`：基于 gaps 生成补问清单
- `status_guidance`：建议状态流转与理由（可选小模型/同步）

### slot filling（缺参补齐方式）
- 当 deep link 或对话缺少关键参数时：
  - 先用“选择题式问题”追问（例如只差 rubric_id，就让 HR 选 rubric 列表）
  - 参数齐全后再触发 auto-run

---

## 聊天页输出卡片规范（强制可复核）

### DJ 卡片
- `job_title`
- `version`
- `dj_json` 可折叠展示
- `compliance_notes`（可解释合规备注）
- `evidence_refs`（可选：展示检索关键片段引用 id）

### Evaluation 卡片（核心）
- `overall_score` + `recommendation`
- `criteria_scores[]`：
  - `criterion_name`
  - `score`
  - `confidence`（由 evidence gating 决定）
  - `reason`
  - `evidence_quotes[]`（来自简历原文片段）
- `missing_info_requests[]`（可直接复制到面试追问）
- `retrieval_trace`（阶段标签：Hybrid/Rerank/Small-to-Big）

---

## 聊天页“可玩性增强”（在 B 模式下仍能控）
1. “解释某项评分”按钮
   - 点击后 intent=`resume_justify`，自动定位 criteria 卡片
2. “一键重评”
   - intent=`resume_evaluate`，但参数允许只替换 rubric 或 standards KB
3. “证据高亮定位”
   - evidence_quotes 点击后在 resume_text 片段内定位（UI 层增强）
4. “缺口雷达图”
   - missing_info_requests 按 criteria 维度结构化渲染（可选）

---

## 聊天页失败体验（必须可修复）
- JSON 校验失败：
  - 默认展示“一键重试（严格模式）”
  - 返回 error_code + repair_hint，指导 HR 先换 rubric 或补充 standards KB
- 解析失败（resume parse_failed）：
  - 提示原因（pdf 无文字层等）
  - 推荐上传可解析格式（.txt/.docx）或提供可提取文字版本

