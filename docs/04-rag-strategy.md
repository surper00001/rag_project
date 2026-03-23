# RAG 编排策略（Small-to-Big / Hybrid / Rerank）与端点映射矩阵（v2）

## 为什么需要三种 RAG（在 HR 场景的不同“裁判角色”）
- `Hybrid`：解决“关键词/条款号/否决项短语”与“语义相近”同时覆盖。
- `Rerank`：解决“初检相关但不够裁判”的证据质量问题。
- `Small-to-Big`：解决“证据/缺口闭环”，先小范围抽取与对齐，再大范围补齐。

---

## 统一抽象：Retriever Pipeline（输入/输出）

### Pipeline 输入（统一设计层约定）
- `query_or_topic`：job_title + requirements / 或 criteria topic
- `resume_text`（可选，仅用于 StageA evidence 抽取约束）
- `rubric_json`（可选，仅用于 criteria topic 推导）
- `standards_context`（由知识库检索得到的候选片段）
- `tenant_knowledge_base_ids`（必须 tenant 内）

### Pipeline 输出（必须给 LLM 用）
- `candidate_chunks[]`：候选证据片段（含 metadata/score）
- `retrieval_trace`：
  - Hybrid 阶段的关键词命中统计（可选）
  - rerank 后 top evidence ids
  - Small-to-Big 的 gaps/topics 列表

---

## Small-to-Big（两阶段）规范（证据门控版本）

### StageA（Small）：抽取与映射
- 输入：初检候选证据
- LLM 任务（设计层）：输出
  - `criteria_evidence_draft`：每个 criteria 的 evidence_quotes 草案（来自 resume_text）
  - `rubric_alignment_map`：证据如何映射 score_scale 口径（引用 rubric 文本解释）
  - `evidence_gaps`：哪些 criteria 缺证据或证据不足

### StageB（Big）：补齐与最终输出
- 根据 `evidence_gaps` 扩展检索：
  - 扩展查询 topic（基于缺口词）
  - 增大 top_k / 增加多 KB 检索
- LLM 任务（设计层）：输出最终
  - `evaluation_json` 或 `dj_json`
  - 如果证据仍不足：必须降置信度并把缺口落到 missing_info_requests（不得硬补）

---

## Hybrid（关键词+向量）规范

### 目标
- 让检索既能“语义相近”，也能“条款命中”。

### 合并策略（设计层）
- 关键词侧 TopN（例如 10）
- 向量侧 TopN（例如 10）
- 去重后加权融合：
  - `final_score = 0.6 * vector_score + 0.4 * keyword_score`（权重可配置）
- 选取融合结果 TopK 交给 Rerank 或 Small-to-Big StageA

---

## Rerank（精排）规范

### 目标
- 让证据片段更像“裁判依据”，而不是“相关但无用”。

### 精排规则（设计层）
- rerank 评分更关注：
  - criteria 定义命中程度
  - 是否包含可引用的实体/技能/数字/结论性语句
  - evidence_quotes 是否容易从 resume_text 中找到对应支撑

---

## 端点映射矩阵（必须写死）

### 端点 -> pipeline 组合
| 业务动作 | 必用 Pipeline | 可选 Pipeline |
|---|---|---|
| `dj_generate / dj_rewrite` | Small-to-Big + Hybrid + Rerank | rerank_top_k 调参、auto 或强制 |
| `resume_evaluate`（核心） | Hybrid + Rerank + Small-to-Big（证据门控） | 证据不足时触发 StageB 扩展 |
| `rubric_explain`（解释口径） | Hybrid（对齐术语） | 允许 Rerank 提升可读性 |
| `missing_info_questions` | Rerank（缺口证据质量） + Small-to-Big | 可只做同步生成 |

---

## 端点编排时序图（resume_evaluate，三类 RAG 都显式体现）
```mermaid
flowchart TD
  A[Hybrid检索：keyword+vector] --> B[Rerank精排]
  B --> C[Small-to-Big StageA：抽 evidence_quotes + criteria mapping]
  C --> D[识别 gaps -> 扩展检索]
  D --> E[Small-to-Big StageB：补齐 + 生成 final evaluation_json]
```

