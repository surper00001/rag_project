# 多 UI 库无冲突接入规范

## 库分工

- `shadcn/ui`: 主体组件系统（按钮、表单、卡片、布局）。
- `@radix-ui/react-dialog`: 仅补充 headless 原语（`components/headless`）。
- `recharts`: 仅用于可视化（`components/charts`）。
- `framer-motion`: 仅用于微交互（`components/motion`）。

## 冲突规避

1. 不引入任何 UI 库的全局主题 CSS。
2. 组件样式统一消费已有 token（`--primary`、`--border`、`--radius-*`）。
3. 不在业务页面直接使用第三方原生组件，统一经本地封装组件使用。
4. 所有交互组件保留 `focus-visible` 与键盘可达性。
