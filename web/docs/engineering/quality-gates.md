# 质量门禁与工程流程

## 本地必跑命令

- `npm run lint`
- `npm run typecheck`
- `npm run test`
- `npm run build`
- 或一键：`npm run check`

## CI 规则

- 使用 `web-ci` 工作流执行同一套门禁，确保本地与 CI 一致。
- 仅当 `web/**` 变更时触发，减少无关流水线开销。

## 测试策略（先骨架，后补充）

1. 工具层：`lib/*` 单测（纯函数优先）。
2. hooks 层：异步状态和边界条件测试。
3. 页面层：关键路径 smoke test（鉴权、错误态、空态）。
