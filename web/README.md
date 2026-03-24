# AI Project — Frontend (Next.js)

Next.js 15 前端脚手架，面向 AI 项目；后端为 **Python**，单独搭建。本仓库强调 **可读性、可扩展性、可维护性**，便于团队协作。

## 技术栈

- **Next.js 15** (App Router) + **TypeScript**
- **Tailwind CSS** + **shadcn/ui**
- **ESLint**
- **axios**：统一 HTTP 请求
- **Zod**：校验与类型推断（`lib/schemas/`）
- **React Hook Form** + **@hookform/resolvers**：表单
- **TanStack React Query**：服务端状态与请求缓存
- **date-fns**：日期处理
- **Prettier** + **prettier-plugin-tailwindcss**：格式化与 class 排序

## 快速开始

1. 安装依赖（已完成）：`npm install`
2. 复制环境变量：`cp .env.example .env.local`，并填写 `NEXT_PUBLIC_API_URL`（Python 后端地址）
3. 启动开发：`npm run dev`，访问 [http://localhost:3000](http://localhost:3000)

## 目录约定（团队协作）

```
app/                    # 路由与页面
components/
  ui/                    # shadcn 原子组件
  layout/                 # 布局组件（Header、Sidebar 等）
  features/              # 按功能域划分（如 chat/、settings/）
lib/
  utils.ts               # cn() 等工具
  api/
    client.ts            # 统一请求封装（baseURL、超时、错误处理）
    endpoints.ts         # 接口路径常量
  types/                 # 与后端 API 契约一致的 TS 类型
  schemas/               # Zod schema（与 types 对齐，用于表单校验与推断）
  constants.ts           # 前端常量
hooks/                   # 自定义 hooks（如 useChat、useApi）
```

- **请求后端**：统一通过 `lib/api/client.ts` 的 **axios** 实例与 `apiFetch()`，路径使用 `lib/api/endpoints.ts` 中的常量；高级用法可用导出的 `apiClient`（拦截器、取消请求等）。
- **类型**：请求/响应类型定义在 `lib/types/`，与 Python 后端 schemas 对齐；禁止在业务代码中使用 `any`。
- **环境变量**：仅通过 `lib/api/client.ts` 或 `lib/constants.ts` 读取 `NEXT_PUBLIC_*`，不在组件内散落 `process.env`。

## 环境变量

| 变量 | 说明 |
|------|------|
| `NEXT_PUBLIC_API_URL` | Python 后端 base URL（如 `http://localhost:8000`） |

敏感信息（如 `OPENAI_API_KEY`）仅配置在 **Python 后端**，前端不持有。

## 脚本

- `npm run dev` — 开发
- `npm run build` — 构建
- `npm run start` — 生产启动
- `npm run lint` — ESLint
- `npm run typecheck` — TypeScript 类型检查
- `npm run test` — Vitest 单测
- `npm run check:deps` — Query/UI 关键依赖检查
- `npm run check:styles` — 高冲突样式库检查
- `npm run check` — deps + styles + lint + typecheck + test + build 一键检查
- `npm run format` — Prettier 格式化
- `npm run format:check` — 检查格式

## 工程化文档

- `docs/engineering/baseline-audit.md`
- `docs/engineering/architecture-boundaries.md`
- `docs/engineering/design-system.md`
- `docs/engineering/data-layer.md`
- `docs/engineering/query-governance.md`
- `docs/engineering/query-ssr-csr-contract.md`
- `docs/engineering/quality-gates.md`
- `docs/engineering/feature-scaffold.md`
- `docs/engineering/ui-libraries-no-conflict.md`

## 更多

- [Next.js 文档](https://nextjs.org/docs)
- [shadcn/ui](https://ui.shadcn.com)
- 后端搭建与 RAG/数据库 分层建议见项目根目录下的脚手架方案文档。
