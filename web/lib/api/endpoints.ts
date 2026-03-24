/**
 * API 路径常量，与 Python 后端契约一致。
 * 新增接口时在此声明，避免魔法字符串。
 * 与 lib/api/client.ts 中的 base URL 拼接使用。
 */
export const endpoints = {
  /** 对话 / 流式（与后端 /api/v1/chat 对齐） */
  chat: "/api/v1/chat",
  /** RAG 检索 */
  rag: "/api/v1/rag/query",
  /** 认证 */
  login: "/api/v1/auth/login",
  register: "/api/v1/auth/register",
  refresh: "/api/v1/auth/refresh",
  logout: "/api/v1/auth/logout",
  /** 当前用户画像与标签（需登录） */
  profile: "/api/v1/me/profile",
  tagOptions: "/api/v1/me/tags/options",
  hrTask: (taskId: string) => `/api/v1/hr/tasks/${taskId}`,
  knowledgeTask: (taskId: string) => `/api/v1/knowledge/tasks/${taskId}`,
} as const;
