export const queryKeys = {
  auth: {
    profile: () => ["auth", "profile"] as const,
  },
  admin: {
    tenants: () => ["admin", "tenants"] as const,
    users: (tenantId: string) => ["admin", "users", tenantId] as const,
  },
  hr: {
    task: (taskId: string) => ["hr", "task", taskId] as const,
    candidates: (tenantId: string) => ["hr", "candidates", tenantId] as const,
  },
  knowledge: {
    list: (tenantId: string) => ["knowledge", "list", tenantId] as const,
    task: (taskId: string) => ["knowledge", "task", taskId] as const,
  },
} as const;
