import type { QueryClient, QueryKey } from "@tanstack/react-query";
import { toApiError } from "@/lib/api/errors";

export type QueryErrorLogger = (payload: {
  code: string;
  message: string;
  queryKey?: QueryKey;
  meta?: Record<string, unknown>;
}) => void;

let errorLogger: QueryErrorLogger | null = null;

export function registerQueryErrorLogger(logger: QueryErrorLogger) {
  errorLogger = logger;
}

export function reportQueryError(error: unknown, queryKey?: QueryKey, meta?: Record<string, unknown>) {
  const apiError = toApiError(error);
  errorLogger?.({
    code: apiError.code,
    message: apiError.message,
    queryKey,
    meta,
  });
}

export async function invalidateByPrefix(queryClient: QueryClient, queryKeyPrefix: QueryKey) {
  await queryClient.invalidateQueries({ queryKey: queryKeyPrefix });
}
