# 设计系统落地规范（shadcn/ui + Tailwind v4）

## Token 层级

- 基础层：`--background`、`--foreground`、`--border`、`--ring`。
- 语义层：`--primary`、`--accent`、`--destructive`。
- 业务状态层：`success / warning / error / info`（通过语义 class 映射，不直接写死颜色）。

## 主题策略

- 亮暗主题通过 `next-themes` 的 `class` 模式切换。
- 品牌 palette 通过 `theme-ocean | theme-violet | theme-slate` 叠加实现。
- 组件只消费 `bg-primary text-primary-foreground` 这类语义 token class。

## 组件样式策略

1. 优先使用 shadcn/ui + CVA 的 `variant/size`，避免页面内 if-else 拼 class。
2. 一次性样式（one-off）最多允许在页面局部容器；若重复两次以上，抽离组件。
3. 输入、按钮、卡片优先延用已有 `ui` 原子组件，不在 feature 内复制。

## 可访问性与一致性

- 所有可交互元素必须具备 `focus-visible` 样式。
- 空态、加载态、异常态使用统一状态组件，避免每页独立实现。
- 新增组件前优先检查 `components/ui` 是否已有等价能力。
