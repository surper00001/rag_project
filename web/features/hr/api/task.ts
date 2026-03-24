import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { HrTaskSummary } from "@/features/hr/types";

export async function getHrTask(taskId: string): Promise<HrTaskSummary> {
  return apiFetch<HrTaskSummary>(`${endpoints.hrTask(taskId)}`);
}
