export const hrQueryKeys = {
  task: (taskId: string) => ["hr", "task", taskId] as const,
  candidateList: (tenantId: string) => ["hr", "candidate-list", tenantId] as const,
} as const;
