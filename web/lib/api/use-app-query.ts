import { useQuery, type QueryKey, type UseQueryOptions } from "@tanstack/react-query";
import { reportQueryError } from "@/lib/api/query-utils";

type AppQueryOptions<TQueryFnData, TError, TData> = Omit<
  UseQueryOptions<TQueryFnData, TError, TData, QueryKey>,
  "queryKey"
> & {
  queryKey: QueryKey;
  errorMeta?: Record<string, unknown>;
};

export function useAppQuery<TQueryFnData, TError = unknown, TData = TQueryFnData>(
  options: AppQueryOptions<TQueryFnData, TError, TData>
) {
  const { errorMeta, ...queryOptions } = options;
  return useQuery({
    ...queryOptions,
    queryKey: options.queryKey,
    // 把错误上下文挂到 meta，便于统一日志/埋点定位。
    meta: { ...queryOptions.meta, errorMeta },
    // 管理台场景默认不把错误抛给 ErrorBoundary，优先就地展示状态。
    throwOnError: false,
  });
}

export function onAppQueryError(error: unknown, queryKey?: QueryKey, errorMeta?: Record<string, unknown>) {
  // 统一错误上报入口：后续可接 Sentry/日志平台。
  reportQueryError(error, queryKey, errorMeta);
}
