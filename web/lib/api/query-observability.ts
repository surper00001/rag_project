import { registerQueryErrorLogger } from "@/lib/api/query-utils";

function safeLog(payload: { code: string; message: string; queryKey?: readonly unknown[] }) {
  if (process.env.NODE_ENV !== "production") {
    console.warn("[query-error]", payload);
  }
}

export function setupQueryObservability() {
  registerQueryErrorLogger((payload) => {
    safeLog({
      code: payload.code,
      message: payload.message,
      queryKey: payload.queryKey,
    });
  });
}
