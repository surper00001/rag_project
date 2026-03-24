import { describe, expect, it } from "vitest";
import { withTenantScope } from "@/lib/api/tenant-cache";

describe("tenant-cache", () => {
  it("带租户维度拼接 queryKey", () => {
    expect(withTenantScope("tenant-a", ["hr", "task", "1"])).toEqual([
      "tenant",
      "tenant-a",
      "hr",
      "task",
      "1",
    ]);
    expect(withTenantScope(null, ["knowledge", "list"])).toEqual([
      "tenant",
      "public",
      "knowledge",
      "list",
    ]);
  });
});
