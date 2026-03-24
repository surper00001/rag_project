# 前端分层边界与命名规范

## 分层职责

- `app`: 路由入口与页面编排，不写业务请求与业务状态机。
- `features`: 业务域切片（如 `hr`、`knowledge`），承载页面对应的业务逻辑。
- `components`: 可复用 UI 组件与布局组件，不绑定具体业务接口。
- `lib`: 基础能力（请求层、工具函数、常量、跨域类型）。
- `hooks`: 跨业务复用 hooks；特定业务 hooks 放入对应 `features/<domain>/hooks`。
- `shared`: 共享但非基础设施的能力（如跨域 schema、错误显示策略）。

## import 规则

1. `app` 可以引用 `features/components/lib/hooks/shared`。
2. `features` 可以引用 `components/lib/shared`，禁止引用 `app`。
3. `components` 可以引用 `lib/shared`，禁止引用 `features/app`。
4. `feature` 间禁止深层互相引用，跨域能力必须走对方 `index.ts`。

## 命名规范

- 目录：`kebab-case`（如 `candidate-evaluation`）。
- React 组件文件：`kebab-case.tsx`，导出符号使用 `PascalCase`。
- hooks：`use-*.ts`。
- 类型：`*.types.ts` 或集中在 `types.ts`。
- 数据转换：`mappers.ts`。
- 查询键：`query-keys.ts`。

## 页面开发约束

- 页面内最多包含：布局编排、路由参数解析、权限 gate。
- API 调用统一放在 `features/*/api` 或 `lib/api`。
- 表单 schema 与 submit 逻辑同 feature 放置。
