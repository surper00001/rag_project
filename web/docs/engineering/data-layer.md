# 数据访问层规范

## 统一入口

- 请求实例：`lib/api/client.ts`
- 错误模型：`lib/api/errors.ts`
- 查询客户端：`lib/api/query-client.ts`
- 查询键：`lib/api/query-keys.ts`

## 约束

1. 页面和通用组件不直接使用 `axios`，统一走 `apiFetch` 或 feature 内 API 函数。
2. 认证头和租户头由拦截器注入，不在业务代码手动拼接。
3. React Query 的 key 必须来自 `query-keys.ts`，禁止魔法数组。
4. 所有 mutation 成功后必须显式 `invalidateQueries` 或乐观更新。

## 错误处理约定

- 网络错误统一映射为 `ApiError`。
- `UNAUTHORIZED/FORBIDDEN` 不重试；可重试错误最多重试 2 次。
- 页面层只处理用户可见文案，错误码判断尽量放 feature service/hooks。
