import { z } from "zod";

/**
 * 与后端 API 契约一致的 Zod schema，可用于表单校验与类型推断。
 * 与 lib/types/api.ts 中的类型保持同步。
 */
export const chatMessageSchema = z.object({
  id: z.string(),
  role: z.enum(["user", "assistant", "system"]),
  content: z.string(),
  createdAt: z.string().optional(),
});

export const chatRequestSchema = z.object({
  messages: z.array(chatMessageSchema),
  stream: z.boolean().optional(),
});

export type ChatMessageSchema = z.infer<typeof chatMessageSchema>;
export type ChatRequestSchema = z.infer<typeof chatRequestSchema>;
