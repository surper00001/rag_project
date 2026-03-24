/**
 * 统一请求封装（axios）：baseURL、超时、错误处理、Bearer 鉴权、401 自动刷新 Token。
 */

import axios, { type AxiosRequestConfig, type RawAxiosRequestHeaders } from "axios";
import { getAccessToken, getRefreshToken, setTokens, clearTokens } from "@/lib/auth";
import { STORAGE_KEYS } from "@/lib/constants";
import { type ApiError } from "@/lib/api/errors";
import { endpoints } from "./endpoints";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "";
const DEFAULT_TIMEOUT_MS = 30_000;

const instance = axios.create({
  baseURL: BASE_URL,
  timeout: DEFAULT_TIMEOUT_MS,
  headers: {
    "Content-Type": "application/json",
  } as RawAxiosRequestHeaders,
});

instance.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  if (typeof window !== "undefined") {
    const tenantId = window.localStorage.getItem(STORAGE_KEYS.tenantId);
    if (tenantId) config.headers["X-Tenant-Id"] = tenantId;
  }
  return config;
});

let refreshing = false;
let refreshSubscribers: Array<(token: string) => void> = [];

function subscribeRefresh(cb: (token: string) => void) {
  refreshSubscribers.push(cb);
}

function onRefreshed(token: string) {
  refreshSubscribers.forEach((cb) => cb(token));
  refreshSubscribers = [];
}

instance.interceptors.response.use(
  (res) => res,
  async (err) => {
    const original = err.config as AxiosRequestConfig & { _retry?: boolean };
    if (axios.isAxiosError(err) && err.response?.status === 401 && !original._retry) {
      const refresh = getRefreshToken();
      if (refresh && typeof window !== "undefined") {
        original._retry = true;
        if (!refreshing) {
          refreshing = true;
          try {
            const { data } = await axios.post<{ access_token: string; refresh_token: string }>(
              `${BASE_URL}${endpoints.refresh}`,
              { refresh_token: refresh },
              { headers: { "Content-Type": "application/json" } }
            );
            setTokens(data.access_token, data.refresh_token);
            onRefreshed(data.access_token);
            if (original.headers) original.headers.Authorization = `Bearer ${data.access_token}`;
            return instance(original);
          } catch {
            clearTokens();
            if (typeof window !== "undefined") window.location.href = "/login";
            return Promise.reject({ code: "UNAUTHORIZED", message: "登录已过期" } as ApiError);
          } finally {
            refreshing = false;
          }
        } else {
          return new Promise((resolve) => {
            subscribeRefresh((token: string) => {
              if (original.headers) original.headers.Authorization = `Bearer ${token}`;
              resolve(instance(original));
            });
          });
        }
      } else {
        clearTokens();
        if (typeof window !== "undefined") window.location.href = "/login";
        return Promise.reject({ code: "UNAUTHORIZED", message: "请先登录" } as ApiError);
      }
    }
    if (axios.isAxiosError(err)) {
      if (err.code === "ECONNABORTED" || err.message?.includes("timeout")) {
        return Promise.reject({ code: "TIMEOUT", message: "请求超时" } as ApiError);
      }
      const data = err.response?.data as ApiError | undefined;
      const apiError: ApiError = {
        code: data?.code ?? "ERROR",
        message: data?.message ?? err.message ?? "请求失败",
        details: data?.details,
      };
      return Promise.reject(apiError);
    }
    return Promise.reject(
      err?.code && err?.message
        ? err
        : ({ code: "NETWORK", message: String(err) } as ApiError)
    );
  }
);

export async function apiFetch<T>(
  path: string,
  options: AxiosRequestConfig = {}
): Promise<T> {
  const res = await instance.request<T>({
    ...options,
    url: path,
    method: options.method ?? "GET",
    data: options.data,
    params: options.params,
    headers: { ...instance.defaults.headers, ...options.headers } as RawAxiosRequestHeaders,
  });
  return res.data;
}

/** 导出 axios 实例，便于需要拦截器、取消请求等高级用法 */
export { instance as apiClient };
