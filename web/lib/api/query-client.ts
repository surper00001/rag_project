import { QueryClient } from "@tanstack/react-query";
import { shouldRetryQuery } from "@/lib/api/query-policy";

/**
 * 全局 QueryClient 工厂：
 * - 统一默认缓存策略，避免每个页面重复配置。
 * - 统一重试行为，避免鉴权错误被无意义重试。
 */
export function createQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        // 数据 60s 内视为“新鲜”，减少重复请求抖动。
        staleTime: 60_000,
        // 10 分钟不活跃后回收缓存，平衡内存与二次进入速度。
        gcTime: 10 * 60_000,
        retry: shouldRetryQuery,
        // 管理台场景通常不依赖焦点切回自动刷新，避免不可控请求。
        refetchOnWindowFocus: false,
        networkMode: "online",
      },
      mutations: {
        // 写操作默认不自动重试，避免重复提交副作用。
        retry: 0,
        networkMode: "online",
      },
    },
  });
}
