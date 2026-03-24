export type ApiErrorCode =
  | "UNAUTHORIZED"
  | "FORBIDDEN"
  | "NOT_FOUND"
  | "VALIDATION_ERROR"
  | "TIMEOUT"
  | "NETWORK"
  | "ERROR";

export type ApiError = {
  code: ApiErrorCode | string;
  message: string;
  details?: unknown;
};

export function toApiError(error: unknown): ApiError {
  if (typeof error === "object" && error !== null) {
    const maybe = error as Partial<ApiError>;
    if (typeof maybe.code === "string" && typeof maybe.message === "string") {
      return { code: maybe.code, message: maybe.message, details: maybe.details };
    }
  }
  return { code: "NETWORK", message: "网络异常，请稍后重试" };
}
