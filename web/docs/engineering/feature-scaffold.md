# 功能开发前置模板（先骨架）

## 路由草案（IA）

- `/hr`：HR 评估工作台
  - `/hr/jd`
  - `/hr/rubric`
  - `/hr/candidates`
  - `/hr/resumes`
  - `/hr/evaluations`
  - `/hr/results`
- `/knowledge`：知识库工作台
  - `/knowledge/bases`
  - `/knowledge/uploads`
  - `/knowledge/tasks`

## 状态模型（任务轮询）

```mermaid
flowchart LR
  pending[Pending] --> running[Running]
  running --> done[Done]
  running --> failed[Failed]
  pending --> failed
```

## 已落地脚手架

- `features/hr`: task API、query keys、polling hook、workflow shell。
- `features/knowledge`: task API、query keys、polling hook。
- 后续新增业务逻辑时，只在 feature 内扩展，不直接堆到页面。
