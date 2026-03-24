# 前端工程化基线审计（2026-03-24）

## 现状结论

- 技术栈已满足工程化基础：`Next.js`、`TypeScript`、`shadcn/ui`、`Tailwind v4`。
- 主题系统已具备雏形（CSS 变量 + 亮暗色 + palette 扩展），但缺少 token 分层文档和命名约束。
- 数据层已具备统一入口（`lib/api/client.ts`），但缺少可复用的错误模型、query key 规范和领域分层。
- 质量门禁基础仅有 `lint/format`，缺少 `typecheck`、测试脚手架和 CI 校验流。
- 目录层级缺少 `features` 领域切片模板，导致后续业务代码容易回到“按页面堆逻辑”。

## 风险点

- 页面组件直接请求 API 的概率较高，后续会出现请求逻辑重复与缓存策略不一致。
- 主题 token 没有形成稳定契约，组件和页面可能出现“直接写颜色”导致风格漂移。
- 缺少测试和 CI 闭环，回归风险主要依赖人工验证。

## 改造原则

1. 页面只负责编排，业务逻辑沉到 `features`。
2. 样式只消费语义 token，不直接写业务色值。
3. API 响应先过 schema/mapper，再进入 UI。
4. 所有关键变更至少通过 `lint + typecheck + test + build`。
