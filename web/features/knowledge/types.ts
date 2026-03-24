export type KnowledgeIngestStatus = "pending" | "running" | "done" | "failed";

export type KnowledgeTaskSummary = {
  task_id: string;
  status: KnowledgeIngestStatus;
  tenant_id: string;
  total_chunks?: number;
};
