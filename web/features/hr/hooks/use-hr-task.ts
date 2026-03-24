import { getHrTask } from "@/features/hr/api/task";
import { hrQueryKeys } from "@/features/hr/query-keys";
import { pollUntilDone } from "@/lib/api/query-policy";
import { useAppQuery } from "@/lib/api/use-app-query";

export function useHrTask(taskId: string | null) {
  return useAppQuery({
    queryKey: hrQueryKeys.task(taskId ?? "unknown"),
    queryFn: () => getHrTask(taskId as string),
    enabled: Boolean(taskId),
    refetchInterval: (query) => pollUntilDone(query.state.data),
    errorMeta: { domain: "hr", action: "fetch-task" },
  });
}
