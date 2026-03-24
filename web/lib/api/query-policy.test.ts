import { describe, expect, it } from "vitest";
import { pollUntilDone, shouldRetryQuery } from "@/lib/api/query-policy";

describe("query-policy", () => {
  it("任务完成后停止轮询", () => {
    expect(pollUntilDone({ status: "done" })).toBe(false);
    expect(pollUntilDone({ status: "failed" })).toBe(false);
    expect(pollUntilDone({ status: "running" })).toBe(3000);
  });

  it("鉴权错误不重试", () => {
    expect(shouldRetryQuery(0, { code: "UNAUTHORIZED", message: "x" })).toBe(false);
    expect(shouldRetryQuery(0, { code: "FORBIDDEN", message: "x" })).toBe(false);
    expect(shouldRetryQuery(1, { code: "NETWORK", message: "x" })).toBe(true);
    expect(shouldRetryQuery(2, { code: "NETWORK", message: "x" })).toBe(false);
  });
});
