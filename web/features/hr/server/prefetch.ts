import type { QueryClient } from "@tanstack/react-query";
import { getHrTask } from "@/features/hr/api/task";
import { hrQueryKeys } from "@/features/hr/query-keys";
import { withTenantScope } from "@/lib/api/tenant-cache";

export async function prefetchHrTask(queryClient: QueryClient, tenantId: string, taskId: string) {
  await queryClient.prefetchQuery({
    queryKey: withTenantScope(tenantId, hrQueryKeys.task(taskId)),
    queryFn: () => getHrTask(taskId),
  });
}
