import type { QueryKey } from "@tanstack/react-query";

export function withTenantScope(tenantId: string | null, key: QueryKey): QueryKey {
  return ["tenant", tenantId ?? "public", ...key];
}
