/**
 * 前端常量，避免魔法数字与散落配置。
 */

export const PAGINATION = {
  defaultPageSize: 20,
  maxPageSize: 100,
} as const;

export const STORAGE_KEYS = {
  tenantId: "active_tenant_id",
} as const;
