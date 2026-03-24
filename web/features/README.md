# Features 目录约定

- 每个业务域一个目录：`features/<domain>`。
- 对外统一从 `features/<domain>/index.ts` 暴露，不允许跨域深层引用。
- 推荐子结构：
  - `api/`：请求函数
  - `hooks/`：业务 hooks
  - `components/`：业务组件
  - `types.ts`：领域类型
  - `mappers.ts`：DTO 与 UI model 转换
