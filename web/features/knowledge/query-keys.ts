export const knowledgeQueryKeys = {
  task: (taskId: string) => ["knowledge", "task", taskId] as const,
  baseList: (tenantId: string) => ["knowledge", "base-list", tenantId] as const,
} as const;
