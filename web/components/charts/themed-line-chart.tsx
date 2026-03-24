"use client";

import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

type Datum = { label: string; value: number };

export function ThemedLineChart({ data }: { data: Datum[] }) {
  return (
    <div className="h-64 w-full rounded-xl border border-border bg-card p-3">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data}>
          {/* 坐标轴颜色绑定 token，确保亮/暗主题自动适配。 */}
          <XAxis dataKey="label" tick={{ fill: "var(--muted-foreground)" }} axisLine={false} tickLine={false} />
          <YAxis tick={{ fill: "var(--muted-foreground)" }} axisLine={false} tickLine={false} width={36} />
          <Tooltip
            contentStyle={{
              // tooltip 也走全局 token，防止图表库默认样式“跳色”。
              background: "var(--card)",
              border: "1px solid var(--border)",
              color: "var(--foreground)",
              borderRadius: "var(--radius-lg)",
            }}
          />
          {/* 主折线统一主色 token，风格与按钮/表单保持一致。 */}
          <Line dataKey="value" stroke="var(--primary)" strokeWidth={2.5} dot={false} type="monotone" />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
