import { getKnowledgeTask } from "@/features/knowledge/api/task";
import { knowledgeQueryKeys } from "@/features/knowledge/query-keys";
import { pollUntilDone } from "@/lib/api/query-policy";
import { useAppQuery } from "@/lib/api/use-app-query";

export function useKnowledgeTask(taskId: string | null) {
  return useAppQuery({
    queryKey: knowledgeQueryKeys.task(taskId ?? "unknown"),
    queryFn: () => getKnowledgeTask(taskId as string),
    enabled: Boolean(taskId),
    refetchInterval: (query) => pollUntilDone(query.state.data),
    errorMeta: { domain: "knowledge", action: "fetch-task" },
  });
}
