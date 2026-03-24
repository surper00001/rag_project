import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { KnowledgeTaskSummary } from "@/features/knowledge/types";

export async function getKnowledgeTask(taskId: string): Promise<KnowledgeTaskSummary> {
  return apiFetch<KnowledgeTaskSummary>(endpoints.knowledgeTask(taskId));
}
