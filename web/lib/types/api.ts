/**
 * 与 Python 后端 API 契约一致的请求/响应类型。
 * 新增接口时在此声明，并与后端 schemas 对齐。
 */

/** 对话消息（示例） */
export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  createdAt?: string;
}

/** 对话请求体（示例） */
export interface ChatRequest {
  messages: ChatMessage[];
  stream?: boolean;
}

/** 对话响应（示例） */
export interface ChatResponse {
  message: ChatMessage;
  done?: boolean;
}
