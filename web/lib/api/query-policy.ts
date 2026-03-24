import { toApiError } from "@/lib/api/errors";

export type QueryPolicyKind = "realtime" | "normal" | "static";

/**
 * 查询策略分档：
 * - realtime: 高频变化数据（任务状态、在线数据）
 * - normal: 常规业务列表/详情
 * - static: 几乎不变的配置项
 */
export const queryPolicy = {
  realtime: {
    staleTime: 5_000,
    gcTime: 5 * 60_000,
  },
  normal: {
    staleTime: 60_000,
    gcTime: 10 * 60_000,
  },
  static: {
    staleTime: 10 * 60_000,
    gcTime: 30 * 60_000,
  },
} as const;

export function shouldRetryQuery(failureCount: number, error: unknown) {
  const apiError = toApiError(error);
  // 鉴权/权限错误重试没有意义，直接让上层处理登录或提示。
  if (apiError.code === "UNAUTHORIZED" || apiError.code === "FORBIDDEN") return false;
  // 其余错误最多重试 2 次，避免雪崩请求。
  return failureCount < 2;
}

export function pollUntilDone<T extends { status?: string }>(data?: T) {
  const status = data?.status;
  // 任务已结束就停止轮询，防止无效请求常驻。
  if (status === "done" || status === "failed") return false;
  // 未结束每 3s 拉一次，兼顾实时性与服务压力。
  return 3_000;
}
