# TanStack Query 治理规范

## 统一入口

- `lib/api/query-client.ts`: 全局 QueryClient
- `lib/api/query-policy.ts`: 重试、轮询、策略分档
- `lib/api/query-keys.ts`: 领域 QueryKey 工厂
- `lib/api/use-app-query.ts`: query 统一包装
- `lib/api/use-app-mutation.ts`: mutation 统一包装
- `lib/api/query-observability.ts`: 失败分类与开发期日志

## 开发规范

1. 禁止魔法 `queryKey`，统一走工厂函数。
2. 轮询统一使用 `pollUntilDone`，在 `done/failed` 自动停止。
3. mutation 必须声明成功后失效策略（`invalidateKeys`）。
4. 业务错误只在 feature 层解释，页面层只做展示。

## 错误分类

- `UNAUTHORIZED/FORBIDDEN`: 不重试，触发登录态处理。
- `TIMEOUT/NETWORK`: 可重试，提示“请稍后重试”。
- `VALIDATION_ERROR/ERROR`: 业务提示，由 feature 决定文案。
